# The total-effect model: one model per Node's column

Level: Beyond
Kind: Method
Runs as: `effects_models.node_effects_of`
Source checked: yes

## What it is

An effects run asks, for each Node of your Causal graph: if this column of the Node moved, how
much would the Target move with it, counting every route by which the change reaches the
Target? That is the Node's total effect. The column the run moves is called an exposure; a
Node may list several, each estimated on its own.

The Toolbox fits one model for each exposure, holding fixed only that exposure's adjustment set (the
columns the graph says to hold fixed; see the entry on adjustment sets). It uses the O-set: of the
valid sets, the one that gives the smallest variance in large samples where relations are straight
lines with independent noise (see the adjustment sets entry). It never fits one model with every
Node in it and reads each coefficient as that Node's estimate: there, each coefficient holds fixed
the wrong things for it, such as the later Nodes through which part of the change travels.

## When the Toolbox runs or proposes it

effects always runs it, in its Node effects step: for each Target, each Causal graph of the
run's list, each Node and each of its exposures, first on every Unit and then on each Segment
the Run file names.

- A numeric Target gets least squares (OLS); a yes/no Target gets a Logit. Each reads every
  row, a few thousand at a time.
- A numeric exposure moves from its 25th to its 75th percentile over every Unit (see the entry
  on that contrast), and each Segment's estimate uses the same two values, so the Segments'
  estimates compare like with like; a yes/no exposure moves from no to yes. On the
  Confirmation part, each estimate moves the exposure between the same two values as its
  estimate on the Training and Validation parts did, or compares the same two levels of a category,
  whichever are best there, so the two measure the same step, and
  the Report says whether it is consistent with the earlier estimate there (below).
- A Segment is estimated only where the graph allows it. If the exposure comes before the
  Segment's column in the graph, it may change that column, and comparing only Units alike in it
  could show a difference the exposure doesn't make. A column at the Target's own Node is ruled
  out too, since it may move with the Target. The Report then gives the reason in place of the
  estimate (see the entry on adjustment sets).
- This is decided for each exposure and each graph, so the same column can be allowed for one
  exposure and not for another, and under one graph and not another.
- If the Segment's column is at the exposure's own Node, the graph doesn't say which came first,
  so the estimate is made, with a sentence saying so.
- A Node with a Unit key can also name what each Unit's events there give: a count, whether any
  happened, or a duration. Tick them in the Dashboard's Causal graph panel, or write them among
  the Node's columns.
- "Inspection: count" is how many visits the Unit made to Inspection, a visit being one of its
  events there. It moves by one visit. A Unit never there has a count of 0, and so
  does one with no visit before its outcome. A Unit with a visit left out for having no time
  has no count, since the number isn't known.
- "Rework: happened" is whether the Unit had any event at Rework. It moves from no to yes. A
  Unit never there has the value "no", and so does one with no visit before its outcome. A Unit with a
  visit left out for having no time, and no visit that counts, has no value, since it may have been there. This and the count tell one thing two ways, so a Node
  names one of them, never both.
- "Picking: duration in hours" is the hours from the first start to the last end, the time
  between events included. It moves by one hour. It needs the Node's start and end times
  attached, and no other date. A Unit never there has no duration, so it is left out of that
  column's estimate and of every estimate that holds the duration fixed, other Nodes' too. The
  Report's Effect estimation section says how many.
- Only events known before the Unit's outcome count. Its time is the Run file's
  `effects.outcome_time_column`, else the date that prepare split the Target's dataset on. Check that
  this date is when the outcome was recorded: with an earlier one, such as the order date, events that
  should count are left out. An event at
  the very time of the outcome doesn't count. The Run file's
  `links.cutoff_column` can name an earlier time to read before. With no outcome time from either, the
  run refuses a dataset that has times: name the outcome's time column or, if the dataset's values never
  change, set `fixed` to true for it in `links`.
- Where an event and the outcome share a day and one of them has only a date, with no hour, their order
  isn't known. The event counts, and the Report warns of it once for each Node, with how many Units have a
  value that rests on such an event. If the event in fact came later, that Node may have followed the
  outcome rather than led to it, and the estimate may be wrong in size or direction. An event dated a
  later day than the outcome never counts. To be surer, attach times of day: name a column that holds them
  as the dataset's `known_at` in `links`, and, where the outcome has only a date, one as
  `effects.outcome_time_column`.
- When an event was known is the first of these that there is: (1) the column that the Run file's
  `links` names as `known_at`; (2) the end time, where the Node names its duration; (3) the date that
  prepare split the dataset on; (4) the dataset's first date column. With (3) or (4), the first date
  the Node attaches is used instead for each event where it is later. So adding a duration can
  change the Node's other estimates. The Report warns where another date of the dataset is later. A
  Node attached to the Target's own dataset is read by the date it attaches alone.
- With an outcome time, an event with no time is left out, since nothing shows that it came before the
  outcome. Where its Node names its duration, so is an event with no end. The Report says how many
  events that is, and how many of all the run's Units it leaves with no value. An estimate that uses a
  missing value leaves its Unit out of its model. Where the value is a count, whether any event
  happened, or a duration, the estimate says how many of the Units it reads are missing it. It reads
  only some parts of the Split, so that number can be smaller than the one in the Units section.
- With an outcome time, a Unit that has an outcome (a row at the last Node) with no time is left out of
  every estimate, and the Report says how many. If a blank there means that the Unit hadn't got there
  yet, such as an unshipped order, take its row out of that dataset: the Unit then counts as one that
  never reached the last Node.
- A Unit that never reached the last Node (it has no row there) has no outcome for an event to come
  after, so its events count with or without a time. Where the Run file names follow-up days, its
  events count only up to the end of those days, so an event with no time is left out.
- A dataset with no times is left out, and the Report warns of it, since its values could have changed
  after the outcome. If they never change, set `fixed` to true for it in the Run file's `links`. A Node
  left with no dataset is then read as one that can't be measured: it has no estimate of its own, and no
  other estimate can hold it fixed.
- The Run file's `links` can name key columns for a Node's dataset, such as site and day for staffing.
  Each Unit then reads the row last known before its outcome, of those with the same site and day as
  its row at the last Node. A Unit with no row at the last Node reads none.
  The Report counts the Units left with no value: those whose site and day have no row at all, and those
  whose rows were only known too late.
  If the dataset's times are only dates, a Unit linked by the outcome's own day reads that day's row, with
  the warning above. Where an earlier day's value is what mattered, link by that day, in a column that
  both datasets have.
- A Node with no Unit key and no keys in `links`, such as staffing, gives each Unit a row from one day: the
  day the Unit was first at the Node that staffing points into, or as many days before it as the Run file's
  `effects.keyless_lag_days` says. Only visits that count give that day, so a Unit whose visits there were
  all left out has no value from staffing either.
- From such a Node, the Unit takes the last row of that day known before its outcome and before its
  follow-up days end. If there is none, the Unit
  has no value from that Node, so every estimate that uses it leaves the Unit out. The Report counts the Units that took an earlier row than the day's last,
  and those left with no value.
- If the times of such a Node, or the outcome times, are only dates, each Unit takes its day's last row,
  even on the day of its outcome, with the warning above. Where the day before's value is what mattered,
  set `effects.keyless_lag_days` to 1: each estimate is then about staffing the day before, not the same
  day.
- The standard errors allow the spread of the misses to change from row to row (HC3 for OLS,
  HC0 for the Logit). Where the exposure's Node, or a Node held fixed, has no Unit key, such as
  staffing per day, Units passing on one day share its values, or most do, so the standard errors are
  clustered by day (or by the row they share, for a linked dataset with no times):
  each day's Units count together, and the interval reads the t distribution on the days less
  one. An estimate clustered the second way counts "shared rows of clean-sites-1": rows of that
  dataset, each read by one or more Units.
- Each graph's estimate sits beside the others', so you see how much the answer depends on the
  drawing. Each Target's estimates, under every graph and in every Segment, are one family,
  their p-values adjusted together by Benjamini-Hochberg. An estimate that isn't made isn't
  counted.

## What it assumes, and how the Toolbox checks

- That the drawn graph is right and complete, so the adjustment set closes every back route
  (see the entry on that clause). Nothing in the data can confirm it. Each estimate but a category
  exposure's carries a measure of how strong something left out would have to be to bring it to
  zero: the E-value for a yes/no Target, the robustness value for a numeric one.
- A straight line in each column the model holds (on the log-odds scale for the Logit), with no
  product of columns. The Toolbox doesn't test the straight lines. Whether the effect depends on
  another column has a test and an entry of its own; the Test ledger calls it the total-effect model
  with a dependence on another column.
- Rows independent of each other, apart from the days the standard errors are clustered on.
  With few days, clustered standard errors run too small (Cameron and Miller put "few"
  anywhere from under 20 to under 50); below 30 days the Report warns.
- That a set of columns other than the O-set wouldn't give a different answer. The Toolbox
  fits the model again, on the same Units, with the smallest set the graph allows, and says so
  where the two estimates lie further apart than the interval is wide.
- The estimate on the Target uses only the Units that reached the end, where the Target is
  recorded; the Report states the share with no outcome there, and says where some of them may only
  have their key written another way, and "reached the end" is a Target of its
  own.

Where a Node that can't be measured, such as market conditions, leaves no valid set, the
estimate isn't made, and the Report says which Node to measure. A category exposure
has no single change to report: each of its levels is compared with the best level instead, or, where
the Run file names no direction as better, with the level with the most Units. That comparison takes
every Unit as independent, even where Units share a day's values, so its interval can then be too narrow.

## Its effect size, and how to read it

The Target's change across the contrast, in the Target's own units, with its interval at the run's
confidence level and n, inside the clause every effects claim sits in: "If the drawn graph is right
and complete, moving pick hours from 4.331 to 6.222 (its 25th to 75th percentile), with distance and
site held fixed, changes delivery days by 0.96 (95% interval 0.90 to 1.02; n = 4,000 Units)."
The figures are rounded so the interval's width shows two figures. Where the interval holds 0, the claim
says "shows no clear change in" the Target, with the same number and interval: the data fit a rise, a
fall or no change. In the same way, a level of a category exposure is "higher" or "lower" than the level it
is compared with only where its interval leaves out 0, and otherwise "isn't clearly higher or lower".
Those comparisons of a category's levels are made together, and their intervals are widened for that. No
other interval is widened for how many estimates the run makes, so among many estimates a few can look
clear by chance. The adjusted p-value allows for how many there are.

For a yes/no Target the change is in the share of Units with the Target yes, in percentage points:
"changes the share of Units where on time is yes by −21.5 percentage points (95% interval −24.9
to −18.1; n = 4,000 Units)". For an exposure of a Node with no Unit key the claim speaks of days, not of any
one Unit: "for Units passing on days with staff at 10.62 rather than 8.318 (its 75th and 25th
percentiles), with nothing held fixed, delivery days changes by −0.41 (95% interval −0.57 to
−0.25; n = 800 Units on 20 days, standard errors clustered by day)", and, with under 30 days, the warning that
its standard errors may run too small. Its p-value, and that p-value adjusted across the Target's
family, come next.

A claim names an exposure made from a Node's events in plain words: "each further visit to
Inspection", "having been to Rework" or "each further hour from first start to last end at
Picking". Tables and charts show
its column's name, such as "Inspection: count". For a yes/no Target, the claim also says which
visit or hour, such as "(from 1 to 2)", since the share of yes moves by a different amount from
another start. The step starts at the median (rounded down for a count), or lower where one more
would pass the most any Unit has. Where fewer than 1 Unit in 20 had been to the Node, or fewer
than 1 in 20 had not, the Report warns that nearly every Unit is the same, so there is little to
compare.

Where the graph draws no path from the exposure's Node to the Target, the graph says the Target
would stay as it is, and the estimate is a check of the graph: "If the drawn graph is right and
complete, moving staff from 8.318 to 10.62 (its 25th to 75th percentile) leaves delivery days as
it is, since causal-graph-2 draws no path from "staffing" to the Target; as a check of that
graph, with nothing held fixed, delivery days changes by −0.41 (95% interval −0.57 to −0.25;
n = 800 Units on 20 days, standard errors clustered by day), where it should stay near 0." An estimate
whose 95% interval leaves out 0 suggests the graph is missing a path. Such an estimate is never
shown as an effect: the Report marks it "(a check)" in its Node's box, its claim shows no
"Effect:" line, only its sentence, and its row in the Report's list of every test made (the Test
ledger) is noted as a check of the graph.

**Is it consistent on the Confirmation part?** Each estimate made on the Training and
Validation parts is made again on the Confirmation part, over the same step of the exposure,
and the two are compared. Where the Confirmation part has no Unit at one of a category's two levels,
the Report says so and gives no estimate. An estimate is consistent with the earlier estimate where the 95%
interval of the difference (the Confirmation estimate less the earlier one) holds 0: the two
differ by no more than chance alone gives with this many Units in each part. For example: "It
is consistent with the earlier estimate on the Confirmation part: the two differ by 0.03 (95%
interval −0.07 to 0.13), within what chance alone gives with this many Units in each part." Where
the difference's interval leaves out 0, it is not consistent with the earlier estimate.
Consistent says the two don't differ measurably; it doesn't show the estimate a second time,
and a small Confirmation part with a wide interval agrees with almost anything. A check of the
graph says instead whether it shows no measurable change from its estimate on the Training and
Validation parts, by the same interval of the difference, and whether its own interval on the
Confirmation part holds 0, as the graph says it should. Where an estimate is consistent but
its own interval on the Confirmation part holds 0 while the earlier one didn't, the Report adds
that the Confirmation part alone can't tell it from 0: a small part can agree with an estimate
without showing it on its own.

## What it can't tell you

- Whether the graph is right: the estimate is only as good as the drawing.
- How the total splits into a part through each later Node. That split needs stronger
  assumptions than a drawn graph gives, and the Toolbox doesn't make them.
- What happens beyond the contrast's span, or for one particular Unit; a keyless Node's
  estimate says what goes with the days, never why one order was late.
- How the Units that never reached the end would have fared.
- Which Node matters most: each estimate moves its own column across its own middle half, and
  a middle half of pick hours and one of distance aren't the same size of change.

## Going further

The estimate is standardized (g-computation, an estimate of the g-formula): the model predicts
every row twice, once with the exposure set to the contrast's low end and once to its high end,
the other columns as they are, and the estimate is the mean of the second less the mean of the
first. For OLS with no product of columns, that is the slope times the contrast's span, and its
interval the slope's times the same span. For the Logit, the mean predicted share moves in a
way no single coefficient shows, so the Toolbox works its interval by the delta method: the
share's change, as a function of the coefficients, is drawn straight near the fit, and its
variance is read from the coefficients' covariance. The p-value comes from the same standard
error, and the family's are adjusted by Benjamini-Hochberg.

The comparison of the two estimates reads each estimate's standard error off its own interval at the
run's confidence level (its half-width over the normal's matching point, 1.96 at 95%, or over the t
distribution's matching percentile, the 97.5th at 95%, on the days less one where clustered by day),
and takes the two as independent, since the Confirmation part's Units are not the others': the
difference's standard error is the square root of the sum of their squares. The difference's
interval then reaches the normal's matching point (1.96 at 95%) of those standard errors either
side, even where both estimates were clustered by day, so with few days it runs a little too narrow,
and a few too many estimates read "not consistent with the earlier estimate". It doesn't ask whether
the Confirmation estimate falls inside the earlier interval: the Confirmation part is smaller, so
its estimate varies more, and a steady estimate would fall outside the earlier interval far more
often than the level allows (1 time in 20 at 95%). Where a Node has no Unit key and the parts share
days, the two estimates aren't fully independent: they move together, so their difference varies
less than the formula allows, its interval runs too wide, and a few too many estimates read
"consistent with the earlier estimate".

Clustered standard errors sum each day's Units' contributions before squaring them, so where
a day's Units move together, a day of a hundred Units counts for less than a hundred
independent rows, and nearer one when they move entirely together. Their small-sample
correction, and t on the days less one, follow Cameron and Miller (2015).

## Sources

- Snowden, J. M., Rose, S., & Mortimer, K. M. (2011). Implementation of G-computation on a
  simulated data set: demonstration of a causal inference technique. American Journal of
  Epidemiology, 173(7), 731-738. Freely readable at pmc.ncbi.nlm.nih.gov/articles/PMC3105284.
  Fitting the outcome model, predicting every row with the exposure set to each value, and
  taking the mean difference: an estimate of the g-formula, the same as standardizing to the
  rows' own mix of the other columns.
- Westreich, D., & Greenland, S. (2013). The Table 2 fallacy: presenting and interpreting
  confounder and modifier coefficients. American Journal of Epidemiology, 177(4), 292-298.
  Freely readable at pmc.ncbi.nlm.nih.gov/articles/PMC3626058. Why one regression's other
  coefficients aren't each column's estimate.
- Cameron, A. C., & Miller, D. L. (2015). A practitioner's guide to cluster-robust inference.
  Journal of Human Resources, 50(2), 317-372. Freely readable from Cameron's page,
  cameron.econ.ucdavis.edu/research/Cameron_Miller_JHR_2015_February.pdf. Clustered standard
  errors, that they run too small with few clusters ("few" from under 20 to under 50), and the
  small-sample correction with t on the clusters less one (sections II and VI).
- Wikipedia, "Clustered standard errors", en.wikipedia.org/wiki/Clustered_standard_errors:
  what clustering does, its correction C / (C - 1) × (n - 1) / (n - k), and the 30 to 50
  clusters practitioners often cite.
- Wikipedia, "Delta method", en.wikipedia.org/wiki/Delta_method: the variance of a smooth
  function of estimated coefficients, from its gradient and their covariance.
- Wikipedia, "Variance", section "Sum of uncorrelated variables",
  en.wikipedia.org/wiki/Variance: the variance of the difference of two uncorrelated
  estimates is the sum of their variances, so the difference's standard error is the square
  root of the sum of their squared standard errors.
- Wikipedia, "Standard error", section "Assumptions and usage",
  en.wikipedia.org/wiki/Standard_error: a 95% interval reaching 1.96 standard errors either
  side of its estimate, so a standard error is the interval's half-width over 1.96.
