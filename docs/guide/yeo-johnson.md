# Yeo–Johnson transform

Level: Beyond
Kind: Method
Runs as: `suite_transforms: yeo_johnson`
Source checked: yes

## What it is

A cousin of the Box–Cox transform (see that entry) that takes any number, zeros and negatives
included. Like Box–Cox it is set by one number, λ (lambda), chosen so the column's values look
most like a bell curve, and it draws in a long tail. It answers "can this column, which has
zeros, be made less skewed without adding an arbitrary 1 before taking its log?"

## When the Toolbox runs or proposes it

prepare's table of shapes gives this transform for a number Predictor with a zero or a negative, and
says it would help where the skew is beyond ±1 (see the "Skew and the Q–Q correlation" entry), λ 1,
which changes nothing, lies outside λ's interval at the run's confidence level, and the transform
straightens the column's normal Q–Q plot. It reads that Predictor alone, never a Target.

prepare makes a Proposal for a column only where the Run file already holds a Decision on its
transform: one you write yourself (the "Skew and the Q–Q correlation" entry shows how), or one from
before version 0.7. Where that Decision goes ahead, it makes `<column>_yeo_johnson` beside the old
column, which stays. The Lineage records your Decision, a rejected one too.

explore straightens a skewed number column itself, with no Proposal and no new column in the
dataset, for a model that tries its columns straightened (see "Guided search") and for a pair of
columns (see "Interaction Feature"). It uses Yeo–Johnson where a Training value is zero or
negative, at the λ that fits the Training values best, and only where the skew is beyond ±1 and
the transform brings it nearer 0. A later value below every Training one is read as it is, since
Yeo–Johnson takes any number; only Box–Cox raises one to the smallest Training value. The Model card
names each column straightened, with its λ and the formula to work it by hand.

## What it assumes, and how the Toolbox checks

Nothing about the sign of the values. It is not the same at every scale: the best λ for a column
in dollars differs from the best for the same column in cents, so λ belongs to the column in the
units it has, and the Proposal says which λ it fitted. log(1 + value) has the same weakness
without that fit: its added 1 is a fixed, arbitrary amount (a dollar, or a cent, depending on
the units), nothing in the data chose it, and where values move between zero and above it, a
difference measured on it can be made almost any size just by changing the units, dollars to
cents say (Chen and Roth). So the Toolbox never offers it by default. λ is worked out on a
seeded sample of at most 200,000 of the column's values, which the Proposal states with its
seed.

## Its effect size, and how to read it

The Proposal says first that the Run file holds a Decision on the column's transform, which is why
there is one. It then gives λ's best value and its interval at the run's confidence level, which it
proposes as it is (never rounded, since λ 0 would be log(1 + value) for the values at or above
zero), and the skew and Q–Q correlation before and after: "refunds has zeros or negatives, so
Yeo–Johnson is used ... Its best λ is 0.21 (95% interval 0.18 to 0.24), which is proposed: the
transform brings the skew to 0.40".

## What it can't tell you

Whether a model does better with it: explore's models, on the Validation part, say that. Its
coefficients are hard to read in business units, since no simple unit belongs to the new column;
for an easy reading, keep the raw column, or name a better-behaved one yourself.

## Going further

For a value at or above zero it is `((value + 1)^λ - 1) / λ` (or `log(value + 1)` when λ is 0); for
a negative value it is `-((1 - value)^(2 - λ) - 1) / (2 - λ)` (or `-log(1 - value)` when λ is 2).
SciPy gives λ's best value by maximum likelihood but no interval, so the Toolbox writes its own:
every λ whose log-likelihood comes within a set gap of the best, half the chi-squared point on 1
degree of freedom at the run's confidence level (1.92 at 95%), found each side by a root search. A
test in the Toolbox checks that this interval holds the true λ about 95 times in 100 on samples
drawn with a known λ.

## Sources

- Wikipedia, "Power transform", en.wikipedia.org/wiki/Power_transform, the section
  "Yeo–Johnson transformation": the formula, which takes zeros and negatives, and λ 1 as no
  change.
- SciPy, `scipy.stats.yeojohnson`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.yeojohnson.html,
  `scipy.stats.yeojohnson_normmax`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.yeojohnson_normmax.html, and
  `scipy.stats.yeojohnson_llf`,
  docs.scipy.org/doc/scipy/reference/generated/scipy.stats.yeojohnson_llf.html, which the
  Toolbox calls: the formula, λ by maximum likelihood with no interval, and the profile
  log-likelihood the Toolbox's interval is read from.
- Chen, J., & Roth, J. (2022). Logs with zeros? Some problems and solutions. Freely readable at
  arxiv.org/abs/2212.06080. A difference measured on log(1 + value), or any log-like transform
  defined at zero, can be made almost any size by changing the units of the value when some
  values move between zero and above it.
