# Checking the winning model's lead

Level: Green Belt
Kind: Method
Runs as: `winner_checks.checks_of`
Source checked: yes

## What it is

Three Data packet graphs show where a model's lead comes from, how often each model comes first
when the Toolbox resamples whole Units, and how predictions match actual values. Open
`packet/graph/` inside the run folder. The SVG names start with `winner-lead-`,
`winner-stability-`, and `winner-predictions-` and include the Target's name. A Unit is
the row or group of rows the Split keeps together, such as all the orders from one customer.

## When the Toolbox runs or proposes it

Explore draws the graphs for each Target from its Confirmation results. It maps the models
picked from the Validation leaderboards and includes the plain fit, a baseline with no
Predictors. For a number or yes/no Target the
original leaderboard supplies the winner and the highest-ranked other mapped model supplies
the comparison. For a Target with several classes, the original leaderboards each rank one
class against the rest. The whole-Target graph pairs the two models with the lowest log loss
across the classes. Log loss gives a larger penalty to a low predicted chance for what happened.

## What it assumes, and how the Toolbox checks

The ranking and lead checks use the scored rows and the Split's whole Units. The ranking
uses the same Unit draws as the scores. A small bin may show its point without an interval
if a resample draws none of its Units.

## Its effect size, and how to read it

- **Where the winner leads.** A negative difference favors the winner. Each point compares
  the two models' mean absolute error for a number Target or mean log loss for a yes/no
  Target or a Target of several classes. The lines show intervals at the run's confidence
  level. The graph bins up to five Predictors by fifths or pooled levels, checks Segments
  that can be re-formed, and shows calendar months and saved Periods where present. The
  share is of the net overall lead.
  A strong bin can contribute more than 100% when the winner loses elsewhere.
- **How often each model ranks first.** Each bar shows the share of whole-Unit resamples on
  which the model comes first. For numbers, smaller median absolute error ranks first, with
  smaller 90th-percentile error breaking ties. For yes/no, larger AUC ranks first. AUC
  measures how well predicted chances put yes rows above no rows. Calibration closer to zero
  breaks ties. It measures the gap between the observed share of yes and the mean predicted
  chance, as explained in The calibration curve. For several classes, the whole-Target
  comparison uses the smallest log loss across all classes. Two tied models each get half
  the credit for coming first on that resample.
- **Predicted against actual.** Inspect each model's panel for departures from the diagonal
  and for predictions that bunch together. On a yes/no Target the plot shows predicted
  chance horizontally and the observed share of yes vertically. The panel also gives the
  number of distinct predictions.

**When the Report warns**

- `suite.winner_min_first_share` defaults to 0.5. The Report watches the Validation winner
  on both Validation and Confirmation. It warns if that model ranks first in fewer than
  half the resamples on either part.
- A change in the model that comes first between Validation and Confirmation fires a warning.
  It ranks by the leaderboard's rule, or for a Target with several classes by the smallest
  log loss across all classes, and names the models it ranks: the ones the graphs compare. A
  model scored on the Confirmation part only as a Segment's best may miss by less, but is
  not ranked here. The winner stays the one chosen on the Validation part.
- `suite.winner_max_lead_share` defaults to 0.5 and `suite.winner_small_bin_share` defaults to
  0.2. By default the Report warns if a bin holds under 20% of Confirmation rows and
  contributes over 50% of the net lead over the runner-up.
- `suite.winner_min_distinct` defaults to 5. Fewer distinct predictions for a number Target
  fires a warning. The plain fit deliberately uses one prediction for a number Target,
  so it can trigger this warning by design.
- For a yes/no Target, a chosen model whose log loss on Validation is no better than the
  baseline's fires a warning, which gives both. It is also on that model's Model card. Use the
  model to put rows in order, and don't read its chances as probabilities (see "Log loss").

Each warning goes in that Target's Models section. If you edit a warning limit and run
`go()` again, the Report uses the scores already in the Checkpoint. Use the warning to
investigate the lead alongside the leaderboard and the held-out scores.

## What it can't tell you

The checks describe these Validation and Confirmation rows. A lead concentrated in one bin
helps locate a difference in the two models' errors. Use that information to investigate
what the bin contains.

## Sources

- `eda_helper.segments.ranking_measures_of` defines how the Model leaderboard ranks
  numbers and yes/no. The calibration curve explains how to read the chances a model gives.
- `eda_helper.intervals.estimates_with_unit_intervals_of` and
  `eda_helper.winner_checks.checks_of` define the whole-Unit intervals and checks.
