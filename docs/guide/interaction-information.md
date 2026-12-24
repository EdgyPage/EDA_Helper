# Interaction information

Level: Beyond
Kind: Method
Runs as: `predictor_record.predictor_record_of`
Source checked: yes

## What it is

A measure of how much two Predictors tell about a Target together, beyond the sum of what each
tells alone. Say a part fails only when a hot oven meets a thin sheet, or a cool oven meets a thick
one. Oven temperature alone tells nothing about failures, and neither does thickness, but the two
together settle them. Interaction information answers "does this Predictor matter only beside
another one, and which?"

## When the Toolbox runs or proposes it

`predictor_record.predictor_record_of` tests each Predictor that a chosen model's list leaves
out, on the Training rows of one Target of any type a model can predict. There is no Decision to
make. A Predictor that didn't show a relation to the Target on its own, but passes this test,
is recorded as interaction-only, with its partner named, rather than as noise.

A number, the Target too, is cut into quarters holding about equal counts of rows; one with four
distinct values or fewer keeps its own values. A category is read by its levels. The Toolbox pairs
the Predictor with every other Predictor offered and keeps the pair with the largest value. More
than 20,000 Training rows are read as a random sample of at most that many, whole Units kept
together, and the record says so.

## What it assumes, and how the Toolbox checks

- **A value above 0 isn't yet a relation.** Noise scores a little above 0 too, and the best of
  many pairs scores higher still. A shuffle test handles both (see "The shuffle test"): it
  shuffles the Predictor alone, looks for its best partner again in each shuffled copy, and
  counts the copies that did at least as well.
- **Many Predictors are judged together.** The p-values of all the Predictors left out are
  adjusted as one family (see "The Benjamini-Hochberg adjustment"), and an adjusted p-value of
  0.05 or less passes. The Toolbox draws at least 99 copies, and more for a larger family, so
  that one Predictor alone can still pass. For example, 99 copies can give no p-value below
  1 / 100 = 0.01, which in a family of 10 is adjusted to 0.1 where only one Predictor reaches it
  and the rest show nothing (see "The shuffle test").
- **Rows can be exchanged.** Where rows share a Unit, such as one customer's orders, whole Units
  trade places. Where too few Units have the same number of rows for that, the rows inside each
  Unit are shuffled instead (see "The shuffle test"). The record says which was done. Where
  neither can be done, it says the test was unavailable, and the Predictor is uncertain, not
  noise.

## Its effect size, and how to read it

The value has no business unit and no direction. For example, the record may say of
oven_temperature: "Together with the Predictor sheet_thickness, it showed more about the Target
than the sum of what each shows alone, at an adjusted p-value of 0.05 or less: p = 0.005 and
adjusted p = 0.02 for interaction information 0.21, where the largest possible for this Target is
0.69". This says that the pair showed something about failures that neither showed alone, some 30%
of the most any pair could. A much smaller share can also pass the test where there are many rows,
so read the share as well as the p-value. Neither says which combinations fail. To see that, look
at the Target over both Predictors at once. The largest possible value depends on the Target, so
don't compare values between Targets. For a yes/no Target it is at most about 0.69 ("Going further"
shows where that comes from).

## What it can't tell you

- Which way the Target moves, by how much, or why.
- Whether a model would predict better with the pair. Only a comparison on the Validation rows
  shows that.
- Whether three Predictors matter only together, since it reads pairs.
- That there is nothing to find. Quarters can hide a pattern finer than a quarter of the rows,
  and a weak one can need more rows than there are.
- That the named partner is the only one. A near-copy of the partner would usually score nearly as
  high.

## Going further

Write I(y; X) for the mutual information between the Target y and a Predictor X (see "Mutual
information"), and I(y; X, Z) for that between y and the pair of X and Z read as one. The
interaction information is I(y; X, Z) - I(y; X) - I(y; Z), in nats, the unit that
natural logarithms give.

Take a yes/no Target that is yes exactly when two fair coins differ. Each coin alone tells
nothing, so I(y; X) and I(y; Z) are both 0. Together they settle the Target, so I(y; X, Z) is
log 2, about 0.69, and that is also the interaction information. No pair can tell more than all
there is to know about the Target, which is its entropy: log 2 for a yes/no Target that is half
yes, less for a rarer yes, and log 4, about 1.39, for a number cut into equal quarters.

The value can be below 0. Two copies of one Predictor tell the same thing twice, so together they
tell less than the sum of the two apart: overlap gives a negative value and working together a
positive one. Where even the best partner gives a negative value, the record gives that value, with
its p-value, as it gives any other. Some books define it with the opposite sign.

## Sources

- Jakulin, A., & Bratko, I. (2003). Quantifying and visualizing attribute interactions. Freely
  readable at arxiv.org/abs/cs/0308002. The formula above, a positive value as synergy (with the
  two-coin example, the exclusive or) and a negative one as overlapping information.
- Wikipedia, "Interaction information", en.wikipedia.org/wiki/Interaction_information: that it can
  be positive or negative, and that authors differ on its sign. The quarters, the shuffle test
  and the threshold are Toolbox choices.
- Guyon, I., & Elisseeff, A. (2003). An Introduction to Variable and Feature Selection. Journal of
  Machine Learning Research, 3, 1157-1182. Section 3.3: two Predictors that are useless by
  themselves can be useful together.
