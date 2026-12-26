# The leakage audit

Level: Green Belt
Kind: Method
Runs as: `leakage.one_column_findings`, `leakage.after_outcome_findings`,
`leakage.child_of_target_findings`
Source checked: yes

## What it is

Leakage is a Predictor that gives its Target away: it holds the answer, or was written down
once the answer was known, so a model fitted on it scores very well on your data and fails on
new cases, where that column isn't yet known when the prediction is made. A refund date
predicts whether an order was refunded perfectly, and is of no use before the refund. The
leakage audit looks at each Predictor before any model is fitted and asks: does this column
give its Target away? It makes four checks, named here as the Run plan's table of leakage checks
names them:

- **One-column score:** in an explore run, how well each Predictor alone predicts the Target. It
  looks for two things. The first is a column too good to be true, with an AUC over 0.95 for a
  yes/no Target, or an R² over 0.9 for a measure: such a column may hold the Target itself, or
  have been recorded with it or after it. The second is an identifier that predicts: an
  identifier, such as a customer number where each Unit is an order, whose values carry the Target
  from the Training part over to the Validation part. The Split keeps each Unit in one part, but
  an identifier other than the Unit key can have rows in both. A model fitted on it learns those
  customers, not something that holds for new ones.
- **Search for a possible child of the Target:** in an explore run, a Predictor whose pattern with
  the others suggests that the Target may change it (see the Markov blanket entry).
- **Search for a named date or date Predictor later than the outcome:** in both, a Predictor whose
  own date, or the date you named for it, is later than the time the outcome is recorded at (the
  Run file's `effects.outcome_time_column`) on any Training row. Only Training rows are compared.
- **Search for a child of the Target in a drawn Causal graph:** in an effects run, a Predictor that
  measures a Node the graph draws an edge into from the Target's Node, so, as drawn, the Target
  moves it rather than the other way round. Only a child is checked, not a Node further down,
  such as a child's child.

Whether a strong Predictor is a leak depends on when its value was recorded, and no score can
show that. A sensor reading taken before a part failed can predict the failure as well as the same
reading taken after it. So the Run plan also lists every Predictor of each Target by what is known
of its time:

- **read before the cutoff by a link:** it comes from another dataset. A value known before the
  outcome is read, and so is one dated the outcome's own day where either has no hour, with a
  warning (see the entry on columns read from linked datasets for what a link and a cutoff are);
- **marked as fixed:** it comes from another dataset whose values you said never change;
- **known before the outcome:** the date you named for it is earlier than the outcome's on every
  Training row;
- **said to be known before the outcome:** you said so, and it rests on your word: nothing checked it;
- **not shown to be before the outcome:** you named a date for it, but there is no outcome date to
  compare it with, or on some Training rows a date is missing or both fall on the same day or time;
- **later than the outcome:** its own date, or the one you named, is later than the outcome's on some
  Training rows;
- **not known:** nothing says when it was recorded. A column of the Target's own dataset that you
  don't name is listed here, however low it scores, unless its own dates are later than the outcome's.
  A column from another dataset is listed by its link instead.

## When the Toolbox runs or proposes it

At the Run plan, the first step of a run, before anything else is fitted:

- explore fits each Predictor alone and proposes leaving out each column too good to be true and
  each identifier that predicts, and each possible child of the Target, one Proposal each, named
  `leave_out:<Target>:<column>`, such as `leave_out:revenue:revenue_echo`. Accepted, the column is
  left out of that Target's Predictors in the run; rejected, it stays in. A column too good to be
  true also warns, so `run.accept_all()` leaves it for you, and deciding it either way needs your
  reason: to keep it, say why the column is known before the Target is. Naming a time for the
  column doesn't withdraw its Proposal, since the plan can't check that what you named is right.
- explore warns of a date Predictor that you haven't named when its own dates are later than the
  outcome's, and goes on. Remove it, or give your reason to keep it.
- effects refuses a date recorded after the outcome and a child of the Target in a Causal graph
  the Run file names, as part of the Run plan's checks: the plan can't be accepted until the
  column is removed from the Target's Predictors (or the dates or the graph are corrected).
- both refuse a Predictor whose named date is later than the outcome's. Both also refuse a date
  Predictor named in the Run file's `columns.known_times` when its own dates are later than the
  outcome's, even if you say there that it was known before the outcome.

To say when a column was known, name it in the Run file's `columns.known_times`. Give the date
column that says when (`known_at`), or set `before_outcome` to true. For example, `{"column":
"discount", "known_at": "quoted_on", "before_outcome": false, "notes": ""}` says that each discount
was known on the day in `quoted_on`. That date is compared with the column that
`effects.outcome_time_column` names, so name that too: with none, nothing is compared.

Not every check can run for every Target. The one-column score reads a yes/no Target or a measure,
so it doesn't run for a Target of several classes. A score for those was tried on one made example
only: one number Predictor and three equal classes, in 20 samples each of 600, 2,000 and 5,000
rows. There the same values score the same whether they were read early or recorded late, so the
score couldn't tell the two apart, and it wasn't added. A run that stops before any model scores
nothing. The Run plan's table of leakage checks says which ran for each Target, and why the others
didn't. In prepare, duplicate rows the Clean dataset keeps (where the `duplicate_rows` Proposal
isn't accepted) are counted in the Report's Split section, with a warning, and the Split keeps
each copy in one part with the row it repeats, so no model is scored on a copy of a row it was
fitted on.

## What it assumes, and how the Toolbox checks

Each Predictor is fitted alone on the Training part and scored on the Validation part, so a
column scores only what carries over to rows the fit never saw. A category, a yes/no column or
an identifier predicts each row by the mean Target of its value's Training rows; a number or a
date by the mean of its bin, 20 bins cut at every 5% quantile of the Training rows, so a
curve is found, not only a straight line. A value with no Training row predicts the mean of
all the Training rows, the baseline. A row missing the Target or the column is left out.

The skill is 1 - (the fit's squared misses / the baseline's squared misses), on the Validation
rows: for a measure, its R² on rows the fit never saw. For a yes/no Target the audit reads the
AUC, the share of yes-and-no pairs whose predictions put the yes higher. An identifier predicts
when its skill's interval leaves out 0, at the run's confidence level, the interval a bootstrap
that resamples whole Units. An identifier on one row each, such as an order number, never
predicts, since no Validation row shares a Training row's value.

## Its effect size, and how to read it

The Proposal gives the column's score alone on the Validation part, such as "revenue_echo
alone predicts revenue with an R² of 0.97 on the Validation part, over 0.9", or for an
identifier its skill with its interval, such as "0.27 (95% interval 0.21 to 0.33, resampling
whole Units), above 0": a skill of 0.27 cuts the squared misses of always guessing the Training
mean by 27%. A refusal names the column and why, such as "billing_date is later than
outcome_date, the time revenue's outcome is recorded at, on 3 Training rows".

## What it can't tell you

Whether a column is a leak: a column may truly predict its Target almost alone, such as a
machine's temperature predicting its fault. The audit flags it for you to decide, with your
reason. Nor does a passing audit say there is no leak: a column recorded after the outcome may
predict only a little. **A column with no warning isn't shown to be safe.** It means only that the
checks that ran found nothing. Where the Run plan lists a column as not known, nobody has said
when it was written. Ask, for each Predictor, whether it would be known at the moment the
prediction is needed.

## Sources

- Kaufman, S., Rosset, S., Perlich, C. and Stitelman, O. (2012), "Leakage in data mining:
  formulation, detection, and avoidance", ACM Transactions on Knowledge Discovery from Data
  6(4): what leakage is, and that a Predictor too good to be true is its first sign.
- Hanley, J. A. and McNeil, B. J. (1982), "The meaning and use of the area under a receiver
  operating characteristic (ROC) curve", Radiology 143(1): the AUC as the share of yes-and-no
  pairs ranked in order, ties counting half.
- Cameron, A. C. and Miller, D. L. (2015), "A practitioner's guide to cluster-robust
  inference", Journal of Human Resources 50(2): resampling whole Units, so rows of one Unit
  stay together.
