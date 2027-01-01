# EDA Helper 0.7: decision log

Append only: a changed decision is a new entry that says what it supersedes. Answers are the user's of
2026-12-26 to [the first research](research/01-feature-engineering-and-tipping-points.md). For the entries marked
**provisional** the user said "all else sounds plausible for now", so each is confirmed again before its build ticket.

## D01 - Where the planning ends (provisional)

At a settled design and build tickets, with the adversarial set measured first. Building waits for 0.6 to merge and CI to pass.

## D02 - The rest of the handoff is researched after the main build

The user: "add them in as research after the bulk of the .7 builds. for all we know, they may be non-issues after the stronger
predictor sweeps. we'll research and decide then."

This covers the order of a Unit's rows, Leads that only reflect a row's size, row weights no fit reads, and time-to-event
effects. Each gets a research ticket, blocked by the last main build ticket.

## D03 - What counts as found (provisional)

The right curve, the right kind of shape, and where it breaks. The simplest chain that draws the curve is named. Exact chains
are counted, not required.

## D04 - Any number of breaks

The user: "it is naive to think there is only ever one break point so this will have to generalize somehow." A search for
breaks finds how many there are, zero included. This widens every place the first research says "a hinge".

## D05 - Rows go to the model that suits them

The user: "I want to be able to input data on a trained model, or set of models, and have that data be routed to the right model
for that type of data [...] one store's 'critical predictor' could be the amount of back orders, the other store's could be the
total volume of orders." They name exponential peeling, clustering and classification of distributions as ways to find where a
different model is needed. How it works is open: see round 2.

## D06 - What a tipping point is for (provisional)

A feature for the models and a finding in the Report, worded as a pattern and not a cause.

## D07 - Load (provisional)

The number columns as supplied, and each relative to its own site's usual peak. No queue counts made from timestamps.

## D08 - Targets (provisional)

Yes/no and number Targets in full. Several classes wait.

## D09 - Transforms are chosen in explore (provisional)

prepare shows shapes only. In explore: raw columns, zero flags, ratios, the shape against the Target, then scaling. Learned on
Training, judged on Validation.

## D10 - Flags (provisional)

At the median, at a searched point, and at zero. Each beside its number, never in its place, and kept only if proven.

## D11 - Ratios (provisional)

0.6's results stand: both ways round, the floor by standard deviations of the logs, the share, and the log ratio as a candidate.
Made from raw columns. The floor is checked again on fresh data.

The entries below are the user's answers to round 2, the same day, after
[the second research](research/02-routing-and-several-breaks.md). "All else you say sounds good" confirms D14 to D16.

## D12 - A router names the model, and that model is loaded

The user: "the input data is fed in to some sort of data classifier, and that data is routed to the model that has been shown to
best serve that data. the data classifier is some sort of map that can return a model identifier and that model is loaded".

- The router is a map from a row's values to a model identifier. Each model is saved as one of its own.
- They also asked to explore one long regression with 0/1 switches, and doubt that it generalizes better. With every switch it
  gives the same predictions as separate regressions, to rounding. It differs only where its slopes are held back towards
  shared ones, and that form stays a rival (D14).
- Models from separate runs aren't routed between: their columns and Splits can differ.

## D13 - The user's own categories, and a route that lets the data speak

The user: "allow the user the ability to make categories [...] every category in an identifier column is treated as its own Study
treatment, but I want a route that lets the data speak. perhpas allow categories set by the user (this is effectively take out as
a predictor) and then one-hot encode the category for an n+1 set of model studies".

- **The user's route:** for a named column of n categories, n searches, each on one category's rows and without the column, and
  one on all rows with the column one-hot encoded. (Reading to confirm in round 3.)
- **The data's route:** Segments found by how the Target responds, on any column known before the outcome.

## D14 - What a routed row gets

One model for each row, named in the output. A store never seen, or with too few rows to place, gets the all-rows model and a
flag. One shared model whose slopes vary by store, held back, competes with the routed one.

## D15 - Each Segment may have its own kind of model

Segments are found with a simple model. The full search runs inside each only once the split has proven itself.

## D16 - Where new data goes in, and the words

0.6's script that predicts new rows does the routing, and adds the route, the model and any warning to each row. Groups stay
"Segments". "Routed model" is a model made of several, each serving one Segment. It enters `CONTEXT.md` with its first build
ticket, so that the glossary doesn't name what the Toolbox can't do yet.

## D17 - Candidate split points come from the residuals

The user: "use data driven techniques like qq plotting to find points where the errors are no longer normally distributed or some
other quantifieable metric. all points where X is greater than x are thus candidates for a model split."

Taken with another metric, since normality didn't find the points: the running sum of the residuals in the Predictor's order
([figures](research/02-routing-and-several-breaks.md#where-the-residuals-point)). It proposes candidates, and placing the breaks together settles them. Stretches are
straight lines on the raw or the straightened scale, with no fixed limit on their number.

The entries below are the user's answers to round 3, the same day. Round 3's questions 19 and 23 got no comment. They are
taken as recommended, and are provisional.

## D18 - n+1 searches, as Segments of one run (provisional)

This confirms the reading in D13. They are Segments and not Studies, since a Study is the folder for one business problem.

## D19 - Routing can be turned off, and every route says what defines it

The user: "make a model override param in the routing or model function to let there be some sort of base case ie no model routing
or specialization. the documentation on what the model routes are and how the programatically generated model names show which
columns 'define' the model ie when some set of column is above some number. The reporting and documentation just has to be honest
in its reporting, the replay script would have to just be able to reproduce the types of model splits."

- The base case is one model for all rows. It is always fitted, and a setting can force it.
- Otherwise a Segment is routed to its own model only where Validation shows that model better. Every category's model is fitted
  and shown, better or not.
- A routed model's name shows the columns and limits that define it. The Report lists every route, those not taken included.
- A Replay script makes every kind of split again.

## D20 - Rows are indexed by Segment once

The user, to no fixed limit on categories: "yes. this is a lot of work, but it technically just splits up the same amount of work
over smaller subsections of the data. we'll need to index the rows on initial checks against the identifier columns to prevent
searching for relevant rows every single time."

- Each identifier column's rows are found once and kept, and every search reads that index.
- The work is the same only where a search reads every row. A stage reads at most 50,000 Training rows (`search.STAGE_TRAINING_ROWS`),
  so on a large dataset n Segments can cost up to n times one search. The Search plan shows this before the run.

## D21 - Splits nest

The user: "yes. I strongly anticipate there is a natural split in weekend-weekday performance". The router may split on a made
feature such as "weekend", which explore makes from a date today. Each split proves itself on the rows it has left.

## D22 - The Report compares Segments (provisional)

As a main finding: each Segment's top Predictors side by side, with its breaks and its number of rows.

## D23 - Pass marks for the adversarial set

The user: "this is a good start for predictions". At 5,000 rows, where the Predictor explains 20% of the Target: the right curve in
at least 80% of tables, the right number of breaks in at least 80%, and something found in at most 5% of tables with nothing
planted. Weaker signals and smaller tables are reported without a mark. Today's Toolbox runs first, as the baseline.

## D24 - One version

The user: "all in one version". Built in this order: transforms and ratios, breaks, routing. Each brings its Replay steps.
This removes the option of moving routing to 0.8.

The entries below are the user's answers to round 4, the same day. "All else as you said" confirms D26 and the whole design as
summarized to them, so the entries marked provisional above (D01, D03, D06 to D11, D18, D22) are settled.

## D25 - Every tested model has a number, and a register holds its full name

The user: "we can standardize model names to hashes or version numbers eg 1, 2, 3...., that route to an internal document with the
full, prettier name. this could be used to programatically reconstruct Replays of every tested model, not just the top ones. We'd
have to start naming models early."

By the maintainer: a number, in the order the fits begin, since a person can say it and type it. The register beside it holds the
full name, the rule that defines the model's Segment, and a hash of what was fitted, so the same model in two runs can be matched.

- The register is made from the Run log. 0.6's D31 allows one record of a run, not two.
- It covers every fit the search tries. This widens 0.6's D06, which gives scripts to shown and confirmed models, and others by
  name. Scripts for the rest are built when asked for, by number, and not all written to disk.
- This supersedes the names proposed in round 4, and D19's "a routed model's name shows the columns": the register's full name does.

## D26 - The routing setting

`routing` in the Run file is `"auto"` (the default: Segments found by the data), `"off"` (one model for all rows), or a column's
name (the user's own categories). The script that predicts new rows takes `"off"` too.

## D27 - Transforms leave prepare's Proposals

The user: "whatever the intended design already is". Read as D09's design. prepare shows shapes and proposes no transform. A person
can still add one by hand, and a Clean dataset that already holds transformed columns works as before.

## D28 - A limit on breaks, and breaks count towards a model's size

The user, 2026-12-26: "let's add a hard cap option for the amount of breaks or some other limit based on the size of the data. I
want the abilty to do unrestricted searches, high cap searches (maybe 50 or so), or a user imposed limt like 2 or 3. This seam
can help testing later. rating models for too much complexity still matters."

- **The setting.** `most_breaks` in the Run file is `"unrestricted"` or a whole number from 0: 50 for a high cap, 2 or 3 for a tight
  one, and 0 for no breaks at all. It holds for each Predictor.
- **The default is `"unrestricted"`** (the maintainer's choice), as D04 and D17 have it. This adds to them and replaces neither.
- **The limit by the data's size always holds,** at every setting: each stretch keeps 03's fewest rows, so a small dataset can't
  reach a high cap. Every break must also be proven, whatever the cap.
- **It is said when the cap bit:** where one more break would have been proven, the Report and the Run log say that the cap stopped it.
- **Size.** Today a model's size is its number of Predictors, so a Predictor with 20 breaks counts as 1 (`steps_explore_model_sizes.py`,
  at `6647edf2`). A model's size becomes its Predictors and its breaks, and for a Routed model those of every Segment's model.
  The Report shows the parts beside the total. As with the smallest list, it also shows the fewest breaks that score about as well.

## D29 - Breaks first, then transforms between them, and no naive grid

The user, 2026-12-26: "if would greatly cut down search times is to find break points first and then sweep in between the break
points for effective transforms instead of trying transforms and then measuring break points". And: "I am trying to develop a
system that avoids naive grid searches".

- **Evidence decides what is searched next.** For each Predictor: does a line miss anything? If not, stop. If so, place the breaks.
  Then try transforms only in the stretches where a line still misses something.
- **One rival is always tried:** a single curve over the whole range, with no break. Without it a smooth curve is read as breaks, in
  40 of 40 tables of each smooth shape ([figures](research/02-routing-and-several-breaks.md#breaks-or-transforms-first)).
- This changes D09's order to: raw columns, zero flags, ratios, breaks, transforms between them, then scaling. It changes D24's order
  of building too: breaks come before transforms.
- The same rule holds for Segments: a full search runs only where a split has proven itself (D15).
- **What is skipped is said.** The working rules ask that every option be measured, so the Run log names each sweep that was
  skipped and the evidence for skipping it. A setting runs every sweep, for tests to compare the two.

## D30 - The takeoff point is what a person is told

The user, 2026-12-26: "we need a way to handle curves and breaks. The breaks are intended to find places where the curve starts to
grow fast."

- **Two things, kept apart.** The *fit* is whatever follows the data best: a line, a curve, breaks, or a curve with breaks. The
  **takeoff point** is read from that fit: where the relation turns steeper than its own average slope for good. A smooth curve has
  one without having a break.
- It is found well even where the number of breaks is wrong ([figures](research/02-routing-and-several-breaks.md#the-takeoff-point)), so the Report leads with it, and breaks are
  detail about the fit.
- A line, or a curve that levels off, has none, and the Report says so. "Growing fast" can also be downwards: a yield that collapses.
- **Provisional, the maintainer's:** the definition of "fast" above, and a pass mark beside D23's: within 10 percentiles of the
  truth in at least 80% of tables that have one, and none reported in at least 95% of those that don't.

## D31 - Everything today's Toolbox can't say gets a way to be said

The user, 2026-12-26, on what ticket 01 marks "no way to say it today": "Make sure we develop ways to say that".

| What can't be said today | How 0.7 says it | Ticket |
|---|---|---|
| Whether a relation is a line, a curve, a bend or a jump | A named shape for each Predictor that matters | 09, 10, 11 |
| How many breaks, and where | Their number, each one's place and interval | 10, 11 |
| Where it starts to climb fast | The takeoff point, with its interval and the range it was read over | 10, 11 |
| That some rows follow their own Predictor, which rows, and how many such groups | Each Segment's rule, rows and top Predictors, side by side | 14, 16 |

- **Each is said in three places that agree:** a sentence in the Report, a row in the Run log that a program can read, and the
  model's entry in the register. 01's scorer reads the Run log, and no one has to interpret a chart.
- **"Can't tell" is one of the answers.** Where the data doesn't settle a curve against a bend, or one break against two, the sentence says
  which are still possible. A shape is never named with more certainty than its test gives.
- Ticket 19 doesn't close while anything 01 marked "no way to say it today" still is.

## D32 - Measurements run side by side, on dev alone

The user, 2026-12-26: "Can we cheaply add proper parallel processing for development only?", and to its place on the list of code
that may start a process: "Yes. Be sure to release resources as they become available."

- `tools/side_by_side.py` runs a measurement's independent jobs in processes of one thread each. It never ships. 0.5's D06 stands:
  the Toolbox starts no process and no thread.
- A process ends after a few jobs and is replaced only while jobs are left, and each job's folder is deleted when it is done. Shown
  with four jobs of 600 MB: 2,123 MB while all ran, 628 MB once three were done.
- Its tests hold that any number of processes gives the results of one, byte for byte.
- Ticket 13 writes each Segment's search as a job of its own, so that a test can run them side by side.

## D33 - A model splits when its residuals say so, at places its breaks suggest

The user, 2026-12-26: "the models should be different if the residuals in the model are not normallly distributed on 0 using the
information about break points and bends in the columns as segmentation clues to programaticallly sweep against".

- **The trigger is the model's own residuals.** Fit the one model, its bends included. Where they don't centre on 0 in some part of the
  rows, that part is a candidate for a model of its own.
- **The breaks, bends and takeoff points are the places tried,** with the categories, in place of a grid. Those of one column are
  tried as splits of the whole model.
- **"Centred on 0" is read along every column inside each part,** not as one average. The average is no guide: a fitted model makes it 0. Of
  100 tables where another column took over past 85%, the average split 0, a normality test 14, and this reading all 100. Where one model with a
  bend was right it split 0 or 1 of 100, under skewed and spreading errors too, where normality split 100 and 30.
- **Not normal but centred** is a warning about intervals and p-values, and no reason to split.
- A split still has to prove itself on Validation (D15). This replaces the rule put to the user just before, that other columns' slopes
  must change: it is what this reading finds, but the residuals are asked first.

## D34 - Judged against a naive grid search, not against a fixed number

The user, 2026-12-26: "Adjust the goal for performance to be relative. I want the best models to at least match the best results in the
naive grid search with higher performance being greatly preffered. We want to match and/or exceed on model performance with less
search time. Some number like 80% on validation scores doesn't make sense depending on how the data noise is generated unless there is
some closed form equation that could be generated based on how to targets were generated."

This replaces the 80% marks of D23 and D30.

- **The rival** is the search with nothing skipped: every transform with its own breaks for every Predictor, every ratio form and order,
  every split, on the same rows, with the same final models. D29's setting runs it.
- **Match, required:** the paired difference in percent caught on fresh rows, 0.7 less the grid, has a 95% interval wholly above -0.5
  points, the limit 0.6 used for harm. **Exceed, greatly preferred:** the interval lies wholly above 0.
- **With less search,** in fits and in seconds, on the same tables.
- **The closed form exists here.** The generator makes each Target from a known function, so the best any model could do is known. Percent
  caught is measured against it: 100 is the true function. Every table shows the grid, 0.7 and that ceiling.
- **Shapes, numbers of breaks, takeoff points and Segments** are given as rates beside the grid's own, by the same rule.
- **One limit stays absolute:** something found in at most 5% of tables where nothing is planted. It is about honesty and not
  performance, and the noise doesn't move it.
- On real data there is no closed form. There the Report compares models on Validation and Confirmation, as today.

## D35 - Search cost is judged by how it scales

The user, 2026-12-26: "You can preserve the timings, just started measuring in terms of scaling instead of raw wall times."

- "Less search" in D34 is read as fewer fits and slower growth: how fits, operations and CPU time change as rows double, as Predictors double,
  and as breaks, forms and Segments are added, for 0.7 and for the naive grid.
- Time is the process's own CPU time, the two methods taken in turn on the same tables. Raw wall times are kept as records and decide nothing.

## Design review of 2026-12-28

The user agreed to the following nine decisions. They extend D01–D35. D41 changes the blanket fallback in the original ticket 15. D39 settles the preference for simplicity when improvement is uncertain. These decisions preserve D01’s build gate and D08’s Target scope. Ticket 32 must measure the loss candidates, margin and stability rule before new defaults are adopted.

## D36 - Q1

**Cite the whole prediction strategy.**

A run has a Run ID. Each complete prediction strategy has a Set ID, even when it uses one shared model. Each fit attempt gets a stable run-local number at start. A Branch ID identifies its place in the tree. A Decision ID identifies a selection or rejection. A recipe hash identifies what was fitted and its fitting context. Retain the sample, domain, settings and fitted parameters needed to reproduce it. Preserve numbers on resume. A failed attempt retains its number and reason. A cache hit refers to the original fit. A rejected offer that never starts a fit has a decision only.

Multiple sets can reference the same fit. Compare sets on their own leaderboards with complexity and performance. Replay a whole set, or any successful fit by number including an early sample and a losing candidate. The set fixes the eligible fits, their domains, routing policy and all-row fallback. Keep D12’s restriction to models within the same run. Owners include 05, 15, 18 and 30.

## D37 - Q2

**Keep one authoritative history.**

The Run log owns the history. Derive a frozen record of the selected set from it. Preserve the Split, fitting membership, terms, transform constants, coefficients, class coding, policies, exact endpoints, comparisons, fallback rules and raw statistical evidence. The Report explains, the prediction script executes without retraining and Replay independently reconstructs and checks. They reference the same decisions. Serving requires only the relevant projection of the record.

Opening older packets preserves the original behavior. Mark unavailable evidence explicitly. A requested re-evaluation receives a separate record and leaves the original result intact. Owners include 05, 17, 18, 30, 31 and 33.

## D38 - Q3

**Account for the decision and the serving model.**

For each prediction retain the decision path, eligible alternatives, chosen fit, fallback reason, transformations applied and prediction. Support separate summaries by model, reached Segment and routing decision. Count each row once within each exclusive view. Distinguish an unseen level, a missing split and too little support even if all three use the same fit.

Retain the option to save the frozen all-row prediction alongside the routed prediction for the same row. With observed outcomes, quantify the change in loss on the same eligible rows and report exclusions. Without outcomes show only the change in prediction. Preserve the ordinary all-row reference and its model number so Replay can reproduce the comparison. A choice of reference with fewer inputs can conflate routing with access to information. Q4 specifies the comparison. Q8 governs local access and sharing. Owners include 15, 16, 17, 31 and 33.

## D39 - Q4

**Compare the specialist and the complete set.**

Each eligible specialist competes with the incumbent serving its domain on the same Validation rows. Compare the assembled set against the strongest shared alternatives on the same eligible population. Give competitors access to the same source information, including columns used to route. Keep the raw all-feature reference, shared transformations, conditional transformations and partially pooled relationships in contention. Distinguish changes in access to information from gains attributable to routing.

Record paired differences and uncertainty, stability across internal resamples, support, Training versus Validation deterioration and the complexity of the complete set. Prefer the simpler solution when the improvement is uncertain. Derive a meaningful improvement threshold from the data relative to the incumbent with an explicit user override. The exact margin, resampling rule and comparison procedure require testing on fresh assignments in 32. Keep Confirmation untouched until the choice is frozen. Owners include 13, 14, 15, 19 and 32.

## D40 - Q5

**Separate selection, decision policy and performance reporting.**

Preserve predictions on their original scale. Compare candidate objectives against the current Toolbox rankings experimentally before changing defaults. Test mean squared error for numbers and Brier loss for Boolean probabilities. Retain the existing ranking measures and report errors in the original units. The design can accommodate multiclass log loss and ranked probability score for ordinal outcomes later. D08’s current routing scope still applies.

Users may specify the optimization objective. Supplying a business cost gives an explicit option to use cost to select the winning set. Supplying costs alone leaves the selection objective intact. Preserve separately which objective selected the set and which policy converted probabilities to decisions. Standard, cost-derived and user thresholds may be applied to the same saved probabilities without refitting. Record settings, the threshold comparison including equality, evidence and separate statistics for each policy. Learn any cost-derived threshold on Validation and freeze it before Confirmation. Owners include 15, 26, 31, 32 and 36.

## D41 - Q6

**Follow validated domains and explain the complete prediction history on demand.**

At a numeric split use ≤ on the lower side and > on the upper side. A supported specialist that loses keeps its validated serving ancestor. This supersedes the earlier all-row fallback for a supported losing child in ticket 15. An unseen level, missing routing value or insufficient Segment support still goes to the all-row model with the reason. A missing predictor required by the serving equation or an invalid transformation refuses that row’s prediction explicitly. Flag extrapolation and apply the saved range policy. Ticket 10 must still test the range policies. Routing off forces the all-row model. A requested number may serve only its trained domain.

On demand reconstruct the complete history for one row, from the shared prediction through each eligible ancestor and specialist. Show input values, rules, transforms, decisions, rejected alternatives and their predictions where valid, ending with the serving number and prediction. Distinguish the historical selection evidence from predictions computed on demand. With outcomes, measure the value of each specialization on the same rows. Without outcomes, report changes in predictions only. Owners include 08, 10, 15, 16, 17, 18 and 33.

## D42 - Q7

**Reproduce the statistics of every evaluation.**

Retain the evidence of every tested fit and set at the stages it actually reached. A rejected candidate gets no new access to Confirmation. A failed fit carries its failure and no invented scores. Show a curated summary first. Make details available locally by number or set, stage, policy, serving model, Segment and route.

- For classification record class order, the positive class, the entire actual-by-predicted matrix, prevalence, accuracy, balanced accuracy, sensitivity, specificity, precision and F1, with per-class results where applicable. Preserve probabilities for AUC, Brier, log loss and calibration. Include threshold, equality, costs by error type and realized total cost per policy.
- For numbers preserve residuals, predicted values, sums of absolute and squared errors, total variation, MAE, MSE, RMSE, R², median and percentile errors, bias, residual distribution and prediction interval coverage where supported.
- For each comparison retain the two predictions or a deterministic way to regenerate them on the same rows. Show changes in loss, corrected and introduced errors, and gains over the all-row fit and each serving ancestor. Keep paired intervals respecting Units and other dependence. Report Training, Validation and Confirmation separately.
- Record eligibility, scored and excluded counts with reasons, weights, denominators and why a measure or interval is undefined. Preserve raw counts alongside weighted results. Pool counts before computing rates. Reconstruct non-additive measures from the underlying predictions and outcomes. Counts alone cannot reproduce AUC, quantiles or paired intervals.

Replay independently recalculates from outcomes, predictions and original membership. Preserve the labels, probabilities, Unit or time structure, policy and inputs required for exact reconstruction in the local packet or its replayable sources. A missing outcome permits a prediction comparison only. Owners include 05, 18, 30, 31 and 36.

## D43 - Q8

**Explore decisions locally and share reviewed evidence.**

A single offline Report connects the executive summary, set comparison, search tree, Segments and transformations, prediction inspector, statistical verification and reproduction. Follow stable keys between them. Show accepted, rejected and skipped paths, screening evidence, constraints, complexity, costs and Training versus Validation history.

The local inspector works on demand. Allow a user to change an input on a copy and recompute features, eligibility, routing, probabilities, decisions, contributions where supported and differences from the original. Preserve the original row and history. Label the exercise as a model response. It cannot establish a causal effect. For equations without an exact additive decomposition show the available evidence and identify the limitation.

Keep real source rows and prediction histories local, with an explicit choice to save a trace. Shared copies permit aggregate results and synthetic examples. Review equations, rules, identifying categories, tree displays and all linked or embedded evidence before sharing. Apply configurable suppression to small groups and check whether totals or other views reveal suppressed cells. Exclude real row histories, raw identifiers, source data and executable prediction or refit scripts. A local Report can generate scripts. Scripts execute predictions or independently refit and verify. Owners include 11, 16, 17, 18, 33 and 38.

## D44 - Q9

**Keep the frozen winner and flag the component.**

Record three independent answers. The selection record says proposed, selected or rejected and gives the screening or Validation reason. A paired independent comparison can support incremental predictive value. A separate, appropriate independent test can support the named relationship. For either check distinguish supported, inconclusive, contradicted and unchecked, with reasons and links to evidence. Show conflicting outcomes together. Keep causal questions separate.

**Retain the frozen model and flag the component.** A failed, inconclusive or absent component check never triggers model selection, refitting, threshold tuning or rerouting on Confirmation. Record the flag beside the affected term, break or Segment and link it to its set. A successful forecast cannot verify each selected term. Keep the original prediction, policy and scores reproducible. Any later redesign is a separate evaluation with fresh evidence.

Define families before verification. Retain the existing distinction between declared primary hypotheses and exploratory analysis, including Holm and Benjamini–Hochberg corrections as applicable. Preserve Units, clustering and temporal dependence. Use an independent check only for a frozen, eligible claim. When no valid check is available, report unchecked. Keep later monitoring separate.

With known truth, measure false discovery rate, missed relationships and power. Also enforce D34’s ceiling of 5% of completely null tables with any finding. Report each measure’s denominator. On real data show the family, correction, adjusted results and uncertainty. Avoid claiming an observed false discovery proportion without truth. Owners include 19, 26, 34 and 37.

## Codex's plan and this one made one, 2026-12-29

After [the review of Codex's work](research/04-review-of-codex-s-work.md) and a second check of `research/v07-transfer` at `85c054f7`.

## D45 - One map

The user: "yes, put the single map on plan/v0.7 with your five changes." This folder is the only 0.7 map. The copies on Codex's branches are read and not kept up.

- The five changes: a first ticket that joins the finished 0.6 (39); 14 grows and then prunes; 32 weighs D39's lean to the simpler model against what a strict bar costs;
  10 compares three policies past Training's range; 34 moves up as research, its first job the broken assumption.
- Every ticket keeps its number. Where the review of 2026-12-28 had been set beside an older ticket's text, the two are now one text.

## D46 - One search that calls itself

The user: "I want a cohesive map for a single recursive graph search to find the best model for a segment."

**Read by the maintainer, and provisional until the user has been through it,** as [the one search](map.md#the-one-search):

- A **branch** is a Segment and the model that serves it. The search runs at a branch, and a split makes new branches that run the same search.
- Everything it can try is a **move**: a ratio, flag, break, curve or split. The branch's own residuals say which moves are worth trying (D17, D29, D33). They aren't separate searches.
- It is a graph and not only a tree, because one Segment can be reached two ways, and is then one branch. The user's own graph of steps, as in Codex's freight search, is a different thing:
  34 asks whether it may join as a move.
- It keeps D29's order as the order within a round until 41 measures it, and D15: simple models while it grows, every kind of model only in the branches that are left.
- "Node" stays the Causal graph's word.

## D47 - Rebuilt in the Toolbox's own style, with the refactor first

The user: "Add a refactor ticket either upfront or keep it as a standing note during the builds when you build it in your style. It's a strong source to copy from but you'll still need to
think instead of blindly merging."

Both, by the maintainer. Ticket 40 is the refactor, before any new behaviour, and changes nothing a user sees. The standing note is in the map's Notes. Nothing of Codex's branches is merged.

The entries below are the user's answers to round 1 on the one map, 2026-12-29.

## D48 - Guided search is the graph search, and the Causal graph is its input

The user: "the graph search is the search for the best model ie guided search instead of grid search. The casual graph as an input is a different thing [...] predictors in one node can only go in that node's targets OR in the downstream node's
targets as an upstream predictor."

- This confirms D46: the graph searched is that of branches and their models.
- The Causal graph is no longer only research. It limits which columns a branch may read, in the main build (42). This changes what D46 says of the user's own graph.
- What stays research (34) is forecasting an upstream step that hasn't happened yet.

## D49 - Three sets: readable, any and mixed

The user: "I want model legibility but models served by PCA and trees are already pushing it. Maybe we should do three separate searches eg legible models and machine readable models, and sets served by both types with legible predictor conditions on
what distinguishes a segment?"

- Three answers are given for each Target: the best set of readable models, the best of any kind, and the best mixed set. What makes a Segment is always said in readable columns.
- By the maintainer, **provisional:** one search and not three, since every model is fitted once and the sets only choose differently among them. 41 measures whether the two kinds want Segments of their own.

## D50 - Round 1 of 2026-12-29, and what moves to 0.8

"All else as you said" settles these as recommended:

- An unsure gain leans to the better score inside the search, and to the simpler choice when the finished set meets the one-model rival. 32 sets the numbers. This narrows D39.
- At most 5% of tables with nothing planted find anything, counted over the whole search and not a step at a time.
- `most_segments`, unrestricted unless set, beside `most_breaks` (D28).
- If 41 shows that recursion adds nothing, the simpler way is built.
- **33, 36 and 38 move to 0.8:** one row's what-if page, choosing by cost, and the shared copy. This narrows D24, and D40 and D43 wait with them. D42 holds for the thresholds and costs that 0.6 has.
- 32 may start now, then 41, then 34, at two processes and the lowest priority.

## D51 - Round 2: how far upstream, which models are readable, and what serves

The user, 2026-12-29: "Q10: how could a column not be on any node? All else as you said." The rest is settled as recommended.

- A Target reads the columns of every Node upstream of its own, not of the nearest alone.
- **A column on no Node.** The graph's file lists each Node's columns one by one (`graph.AttachedDataset`), so a column can be missed though its dataset is on a Node. By the maintainer, answering the question: it takes its dataset's Node where
  there is only one. What is left is a dataset that measures several Nodes, where the column is used with a warning if it is the Target's own dataset, and a dataset on no Node, which is left out and named.
- Readable: the regressions, elastic net and one shallow tree. All else isn't, and nothing built on principal components is.
- The mixed set predicts new rows, unless its gain over the readable set is unsure, and then the readable one. A setting forces any of the three.
- The three share one set of Segments, and each drops those it doesn't need. This settles D49's provisional point, unless 41 shows that Segments of their own clearly do better.

## D52 - Three searches, by which models each may use

The user, 2026-12-29: "I like the idea of model access based on legibility to the graph search. This can accommodate the reporting needs an analyst might need eg interpretable models vs correct models. Search among legible, illegible, then both. Each is
a separate sub study with potentially different segmentations across the dataset."

- The search takes the kinds of model it may use, as it takes the columns it may read (D48). It runs three times: **readable** models, **black-box** models, then **both**.
- Each finds its own Segments. This replaces the shared Segments of D49 and D51. What makes a Segment is still said in readable columns, in all three.
- The second is black-box models alone, where D49's "any" let either kind in. The third is where either may win.
- They are three searches of one run on one Split, and not three Studies, which is the word for one business problem's folder (D18).
- By the maintainer: a Run file setting, `searches`, names which of the three to run, and all three is the default. A fit that two of them ask for is made once (D36). The 5% limit of D50 is over all three together.
- What serves new rows stays as D51 has it, with "both" for "mixed".

## D53 - The one map is agreed

The user, 2026-12-29, on the map with D45 to D52 in it: "All looks good to me". What D46, D49 and D52 marked as the maintainer's or provisional is settled. What 32 and 41 measure can still change it, and then the user is told.

## D54 - The search and its models can be seen

The user, 2026-12-29: "add a ticket for the reports to show the model search progress from the logs in the data packet (or whever they are) and make sure the final model outputs in the sets are legible in the Replay Scripts and the reports. I want
to be able to look at/visualize the models directly."

- 43 draws the search from the Data packet's `run-log.csv`. 44 writes out and draws every model of the final sets, in the Report and from the Replay script.
- By the maintainer: a black-box model has no equation a person can read, and the page says so and shows its curves, its importances and any of its trees. A Replay script prints and draws the models it makes, beside the published numbers.
- Both pages start from a prototype the user marks up.

## D55 - When one model replaces another

Measured in [32](issues/32-protect-the-plain-reference.md), 2026-12-29, following the user's lean in D50. The maintainer computed the main figures again from the raw results, by separate code, and they match.

- **Inside the search, any gain on Validation is enough,** once the search's own test on Training has asked for the change. A strict bar costs 4.6 points at 1,200 rows and 1.6 at 5,000, and spares about 1 false find in 200 tables.
- **At the end, a rival needs a gain of over 1 standard error** to replace the simpler choice. Something was found in 1.2% of 2,000 tables with nothing planted, where any gain finds something in 7.5%.
- The gain is in log likelihood. Today's ranking (AUC, median error) found something in 22.9% of those tables, so it is reported and doesn't choose the set.
- **The price at the end:** 0.8 points at 1,200 rows where a yes isn't rare, and next to nothing at 5,000. Where a yes is in 2% it pays.
- Provisional until 41 has counted the false finds of the whole search.

## D56 - A performance log, and how much signal a model recovered

The user, 2026-12-29: "we're going to need a performance log of the models. Maintain the regular prediction accuracy suite as relevant for the classes and calculate the amount of recoverable signal recovery for the models."

- [45](issues/45-a-performance-log-of-every-model.md) builds it: one row a model, set and part of the Split, with D42's measures for its kind of Target, and signal recovered.
- Every measurement from 41 on writes the same log.
- By the maintainer: with a known truth, signal recovered is D34's percent caught. On a user's data it is an estimate and named as one, and it doesn't choose the model. This adds to D34's last point, which had no such figure for real data.

## D57 - Harder tables, and some kept sealed

The user, 2026-12-30: "Create a ticket to research and then create adversarial tables. You can look at the tables codex made for itself as it made harder tables with multiple nested transforms."

- [46](issues/46-harder-tables-to-break-the-search.md) reads first, then makes them. Codex's plans and the places its search broke are the start. Transforms round a combination of columns, one to three deep, are what neither set has.
- By the maintainer: a table counts only where the true form, fitted on Training, catches at least 80%. Otherwise a miss says nothing about the search.
- By the maintainer: half the families are sealed until 19, so that a search that learned the tables can be told from a better one.
- 14 waits for it, since what breaks the search should be known before Segments are built.

## D58 - Recursion pays a little, and the search fails on wide real data

Measured in [41](issues/41-the-one-search-measured-whole.md), 2026-12-30, and computed again by separate code.

- **The search that calls itself is built.** It caught 2.0 points more than the three procedures once each in a row (1.3 to 2.8), on 552 made tables. D50 said to build the simpler way only if it added nothing.
- **It isn't built on 03's rule for keeping a line as it stands.** On two public tables a plain model beat the search in 20 of 20 repeats. [51](issues/51-columns-that-repeat-each-other.md) mends it first, and 10 and 15 wait.
- At the end: over 1 standard error for the plain reference and for the held-back slopes (with at least 40 yeses), **over 0.5 for the set,** and over 1.645 for a black-box answer in place of a readable one. This changes D55's 1 for the set, by a test written beforehand.
- Something was served in 1.3% of 600 tables with nothing planted, over the three searches together. With a line counted it is 5.8%, over the limit. 51 measures what holding to 5% costs.
- **The refactor is two tickets,** 40 and 52, by the maintainer: the branch first, then the moves.

## D59 - A ranked top five from each search

The user, 2026-12-30: "My intent was to have the best n human readable, non-human readable, and then a combination of both". Asked whether that is a ranked top five for each of the three searches, each entry a complete answer: "yes, a ranked top five for each search. I thought that carried over".

- It should have been in D52. The Leaderboard of 0.6 shows several models, and the three searches had been written as ending in one winner each.
- [15](issues/15-the-router-and-its-rivals.md) makes the lists, [16](issues/16-segments-side-by-side.md) shows them, [18](issues/18-a-script-for-any-tested-model.md) gives each entry a script and [44](issues/44-look-at-the-models-themselves.md) draws it.
- By the maintainer: near copies are one entry, so that the five are different. `suite.leaderboard` says how many, and its default goes from 10 to 5. All are checked on Confirmation once, and the pick is fixed before.
- **Each family's top five too.** The user, asked the same day whether to add it: "Yes". Until now a Report has shown the one best of each family, and that stays, with its five under it. Only the family's best is checked on Confirmation, by the maintainer, so that the check stays small.

## D60 - At least as good as Codex's, on the same data

The user, 2026-12-30: "Remember that we have the data from the Codex searches so our refactored results should match or be better. Call out any weird hard coded things you see in the Codex versions that affects the run logic in a running document you can give me after the refactor."

- **The finished search is run on the tables Codex's searches were run on,** its own seeds and plans, and at least matches the better of its searches on each group of tables (D34's limits). [19](issues/19-the-adversarial-set-again.md) holds it, and 14 and 15 run it before they are done. Outside the Toolbox 41's search already caught 95.4 against 92.4 on its plans.
- On real data too: Codex's loop did as well as a plain model on Wisconsin, where ours failed, so 51 has to close that.
- [The running document](reports/codex-hard-coded-things.md) is kept as the code is read, and goes to the user when 52 is merged. Part of Codex's score rests on break places that its tables were made with, so a match is judged on its tables and on breaks planted elsewhere.

## D61 - Two safety pushes of dev

The user, 2026-12-30: "Do a safety push once the graph search has been confirmed as functional ie no bugs and matched performance". Asked whether that is after 52, and again when the full search matches Codex's: "Yes".

- **First,** when 52 is merged: the standard tests pass and the byte check finds no difference. **Second,** when 14 and 15 are done and the search at least matches Codex's on its own tables (D60).
- The maintainer pushes `dev` alone, after the drift review, the usage and CI records, and a look at every commit for a local path or an email. Never `main`, no export, and the version stays.
- It is for these two pushes. Any other waits for the user's word.
## D62 - How a branch finds its own columns

Measured in [51](issues/51-columns-that-repeat-each-other.md), 2026-12-30, and computed again by separate code. It replaces 03's rule that each line must prove itself beside all the others.

- **Columns are added one at a time,** each held back a little, and rows left out of Training say how many. All stay unless fewer are clearly better. 03's proven ones stand first.
- **The model as a whole is proven, and no line has to be.** In tables with nothing planted, something beyond a line is served in 0.8% and anything at all in 4.3% (3.0 to 6.3, so the limit of 5% isn't shown to hold with lines counted).
- **On seven real tables the loss is at most 0.7% above a plain model's.** 41's search was 495% above on one. Codex's loop is ahead on three of the seven, by 0.4 to 1.5%, and behind on `modechoice`, `star98` and `fair`, by 0.4 to 18. D60's bar isn't met on those three yet: 15 has it to close.
- On made tables whose columns repeat each other it catches 7.6 points more than 41's search. Without copies it isn't shown to match where a yes is in 2%, and does elsewhere.
- It costs reading: the model on Wisconsin has 29 of its 30 columns, and no shorter one did as well.
## D63 - Where the search breaks

Measured in [46](issues/46-harder-tables-to-break-the-search.md) on harder tables, 2026-12-30, and computed again by separate code. The search of 41 and 51 catches 70.0 of a possible 97.4, and Codex's loop 44.7.

- **Half of its failures were never proposed:** no move makes a product, a sum, a difference, a second ratio in one branch, or flags that count only together. [53](issues/53-the-moves-the-search-lacks.md) measures such moves, and 07, 08, 14 and 15 wait for it.
- It isn't shown to match the strongest naive grid (-0.1, -4.5 to +3.6, on 25 tables), which D34 asks for. One table of parity makes the difference.
- **Two things can't be mended by any search:** a column that fails after the model learned from it, and a yes in 2% of 1,200 rows. The Report says so (11).
- Our own fixed numbers held when moved: none was clearly better. Codex's break places cost it nothing here, where the breaks weren't planted at them.
- Something beyond a line was found in 1.5% of tables with nothing planted, and anything at all in 6.8%, over the limit of 5%.
## D64 - Every failure is logged against the answer key

The user, 2026-12-30: "Start tracking when and how the recursive guided search failed against the answer key of what should be the correct answer."

- [The failure log](failures/README.md) has a row for every made table that a measurement scores: the planted answer, what was found, whether it failed, where, and how far short. It starts with 46's 1,259 tables.
- **Each measurement of the search from 53 on adds its tables,** and says which old failures it mended and which new ones it made, by plan. 19 does the same for the finished Toolbox.
- A change to the search is judged by that too: one that gains on average and breaks what was right is said to.
## D65 - Patterns and Segments are looked for on every Training row

The user, 2026-12-30, on a search that tries settings on samples: "Why are we doing this? Shouldn't the search be executed on all available rows to find the statistically viable segments of the days?"

- **Every Training row is read** to score a ratio, a break, a curve, a flag or a split, to place it, to test whether it is there, and to fit the model that is kept. A Segment of 1% of the rows has too few of them in a sample.
- **A sample is for a model's own settings alone,** such as how many trees and how deep. They are tried on 25,000 rows, the better on 75,000 and the best on 200,000, and below 25,000 on all. The winner is fitted again on every Training row, up to the model's own stated limit.
- Today's stages fit on at most 50,000 rows, and the interactions' screen reads at most 200,000. The moves of 0.7 don't inherit either. Their cheap scores are one pass a column, which is what makes reading every row possible.
- Validation and Confirmation stay apart: a Segment found on the rows that judge it would prove nothing.
- Where the memory or the time of a million rows doesn't allow it, the ticket says so with its figures, and the user decides. No limit is put in silently, and a page says how many rows a step read.
## D66 - Each level reads only its own rows, and must prove more

The user, 2026-12-30: "Just run every row without the testing. The segmentation should be indexing the remaining rows at every level such that the raw data should be shrinking at every level causing branch termination against the stricter advancement criteria at every level."

- **No million-row test.** Every Training row is read, as D65 says, and 07, 10 and 14 aren't held for a timing run at that size. Their usual scaling tests stay. The maintainer read "the testing" as this run, and left a model's own settings to be tried on samples as D65 has it.
- **A child takes its rows from its parent's rows,** never from the whole dataset again. The parts of a split share out the parent's rows, so the rows read at one level never add up to more than the level above.
- **The bar rises with depth.** 41's search asked the same of every level: a chance of at most 20% that no slope differs. It is now 20% for the first split, 10% for the second, 5% for the third, and half again at each level after. The user set that it tightens; the halving is the maintainer's choice, and not measured.
- **A branch ends** at the first of these: its bar isn't met on its own Training rows, or it has under the fewest rows for a Segment or under 40 of the rarer outcome. No fixed limit on depth.
- Pruning on Validation stays as it is (D55, D58). A split that passes its bar and hasn't yet paid on Validation still grows, since a crossed weekend shows only one level down.
- **What it may cost:** 41 kept 132 of 204 second splits, 6 of 49 third and 1 of 13 deeper. Third and deeper levels have little to lose. A weak second split could be missed, and the failure log (D64) will show it.
## D67 - Effects and splits each get their own way at a level (provisional)

The user, 2026-12-30: "I almost want to mandate an effects only and split only branch at every level so they don't have to compete at any given level. Is this a valid approach? We'd need to make some sort of caching to catch effects by index so we don't remake every order of combination in every single branch. Almost like a dynamic programming augmentation to our recursive tree search."

- **It is valid.** At each level one way takes every effect the rows support, and the other splits first. They are compared once, on Validation, when the tree is cut back.
- **What is kept is found by its rows and what was already applied to them.** The effects are a set, so the order they came in makes no new entry. A part's own search from nothing depends on its rows alone, so every way that reaches those rows shares it. A part that starts from its parent's effects is an entry of its own.
- **Not settled:** whether it catches more. 41 grew both ways with one ratio a branch, for +0.2 points (0.0 to 0.6) and more fits. 53 asks again with as many effects as asked for, and counts false finds, since two ways give luck two chances, and how often the same rows are reached.
- If it isn't shown better, "every effect, then split" is the simpler rule, where that at least matches today's "whichever is worth more goes first".
## D68 - A Segment ID, a results cache and a likeness between Segments

The user, 2026-12-30: "add the segment ID and results cache to ticket 14. The segment IDs can be used to create similarity indexes between a segment and other proposed segments so we don't have to repeat a segment with rows 1-500 when a new candidate segment of rows 1-501 appears. We'd have to measure where it could be practical to cut off new segments based on the similarity to tested segments but we can add that cut off as its own ticket"

- 14 builds the ID, the cache and the likeness. At first only a Segment of the very same rows is passed over, which can't change an answer.
- [54](issues/54-when-a-segment-is-too-like-another.md) measures how like is too like. Passing over a near one can change an answer, so it needs figures first.
- **Likeness** is the rows two Segments share over the rows either has: 1-500 and 1-501 come to 99.8%.
- By the maintainer: a rule on one number column can cut its rows in fewer places than it has values, so the Segments a search can name are far fewer than the sets of rows there are. What grows is how many are searched in full, and that is what this limits. Places for one split are scored together in one pass, and don't need it.
## D69 - Two Segments can be alike in behaviour, and not only in rows

The user, 2026-12-30: "The percent similarity is naive but useful. add cosine similarity comparisions as well. We might be able to extend this similarity rule to unseen segments to guide deicision rules for segments that are like other segments after one or two transforms."

- **Cosine of rows** joins the share of rows (D68) in 54. For Segments that overlap the two nearly agree, so it may add little.
- **Cosine of profiles** is the one that says something new. A Segment's profile is a list of numbers, one for each column and form tried: how strongly what is left unexplained follows it there, with its sign. Two Segments with no row in common can have the same profile.
- **Alike after a transform:** one site's tipping point at 400 orders and another's at 800 are one rule, once each site's volume is divided by its own usual volume. [55](issues/55-what-one-segment-can-teach-another.md) asks whether a searched Segment can tell the search what to try first in one like it.
- **It guides and never proves.** What is borrowed is tried first, and must still earn its place on the Segment's own rows. Only the same rows are passed over without a look, until 54 says otherwise.
## D70 - The tree search as dynamic programming

The user, 2026-12-30: "mandate segmentation or transform steps and then use a guided approach of similarities on the indexed segments to turn the recursive graph search in to a dynamic programming problem. We need to cache the order of the steps and where they are commutative to find the fruitful orderings."

This makes D67's two ways the design 14 builds towards. 53's figures say what it costs in false finds and fits, and the user hears of it before 14 begins if they speak against it.

- **A subproblem is a set of rows, with the effects already applied and the models allowed.** Its answer is the better of two: every effect, on all its rows; or a split, whose answer is its parts' answers added up. Each subproblem is solved once.
- **It adds up only where a part's answer doesn't depend on how it was reached.** That holds for a part searched from nothing. A part that starts from its parent's effects depends on them, so they are in the key.
- **Steps that commute are one entry:**
  - Two splits: A then B leaves the same rows as B then A.
  - Two effects of one model, fitted together: the set counts, and not the order they were found in.
  - A column made from its own row alone, such as a ratio, and a split: the values are the same before or after.
- **Steps that don't are kept apart:**
  - Anything whose numbers are learned from the rows (a tipping point, a power, a usual value) and a split: it learns something else on fewer rows.
  - Most chains on one column: a sum's log is not a sum of logs. A few are one step in disguise once a line is fitted to them: the log of a root is half the log. Each chain is written in one agreed form first, so that those meet.
- **The order is kept too.** Each entry lists the orders that reached it and which came first. The greedy search can stop early in one order and not in another, and that is what a fruitful order means here.
- **It is the best of what was offered, and no more.** Moves are nominated and not listed in full, so it isn't the best tree there could be.

**It has been done for decision trees.** DL8.5, GOSDT and MurTree search trees this way and keep solved parts by their rows. OSDT and GOSDT have a "similar support" bound and MurTree a similarity bound: an answer for one set of rows limits what a nearly equal set can come to, so the second is skipped only where it can't win. That is D68's cut-off with a proof in place of a guess. STreeD's authors say when it holds: not where a part depends on what was done above it. Read as abstracts and search summaries so far, and not the theorems: 54 reads them first. Ours differ in having a model in each leaf and loss on Validation, so no bound carries over as it is.
Sources: [GOSDT](https://arxiv.org/abs/2006.08690), [MurTree](https://arxiv.org/abs/2007.12652), [STreeD](https://arxiv.org/abs/2305.19706).
## D71 - Steps that come to the same are never made twice

The user, 2026-12-30: "Our set of effects and orders of events are technically combinatorial bt there are some gains that could be made on identifying communative routes and effects and transforms"

The rules are [research 06's](research/06-dynamic-programming-search.md#3-steps-that-commute-on-combined-transforms), each checked there on made rows. They save in three places, the first the most:

1. **Before a column is made.** What a rule says is nothing new is never offered: a log of a product beside the two logs, a sum or difference as the last step beside its two columns, a rank of a log, a root of a square. 53 left 16 of 28's 29 ratio forms out for a reason of this kind, that a bend is fitted later whatever is chosen: the same points, and the whole list took 2.5 times the computing.
2. **Once it is made.** Two made columns are one where their values agree, put on a standard scale with a fixed sign. That catches what the rules miss, and what is only true in this data.
3. **Between routes.** The effects carried into a part are a set, and two splits in either order are the same rows (D70).

- A break and a step that only rises come to the same if the break is kept as a floor with its place moved along.
- What doesn't commute is kept apart: whatever learns a number from its rows, on either side of a split; and a shift inside a log, a root or a ratio.
- **What to expect.** Over all chains of three steps it is a factor of about 5. It makes each step cheaper, and what keeps the search small is still that few are fitted.
- The rest of research 06's recommendations wait for the user's word.
## D72 - Has the work been done on this Segment?

The user, 2026-12-30: "The issue we're having is pruning the best steps doesn't necessarily mean the downstream steps won't have better results. Is there a way to structure our tests that ensures higher signal recovery on every step of the node? Maybe we can search along segments and reuse best calculations from cached steps based on cosine similarity scores threshold to ensure we 'did the work' that can be done on a given segment?"

To be measured in [57](issues/57-has-the-work-been-done.md). By the maintainer:

- **What can be ensured.** On Training, each step kept explains at least as much as before. On new rows nothing can ensure it: that is why Validation and Confirmation are kept apart. The search also keeps the best model it has had, so a step that leads nowhere costs work and not signal.
- **The cosine that says what is left.** Take what the model leaves unexplained, and a made column less what the model's columns already say of it. For a number Target, their cosine squared is the share of what is left that the column would explain on Training, exactly. The largest over every offer is the most that any one further step could add.
- **So "the work is done" is a test and not a guess:** no offer's cosine is above what luck gives on that many rows and offers. One pass tells it.
- **With the cache:** a Segment whose profile is like a searched one's starts from that one's steps, fitted again on its own rows, and then has the same test. If nothing is left, its search is over in one pass. If something is, it goes on from there. Likeness chooses the start, and the Segment's own rows say when to stop.
- **What one step can't see,** two together may show. So a step turned down isn't forgotten: the best few are tried again after each step taken, and in pairs.
- **Size of the fault, in 46:** 65 of 319 failures were offered and not picked, or picked and pruned: 13% of the points lost. Never proposed was 57%.

## D73 - The search is held until its pieces are right

The user, 2026-12-30: "Something is fundamentally off about our combinatorial search strategy if we don't have near perfect signal recovery on a grid search." Then: "guided search through wrong decision boundaries and incomplete effect placement machinery won't help us. We know the answer key, so anything less than 95%+ signal recovery (bounded by noise) is immediiately diagnosiable as a fault of our design." And: "halt progress through the tickets if we need to wait for fable to finish ... don't overbuild if the only tickets left depend on its decisions."

- **The naive grid was not every combination,** though D34 asks for that and it was called so. It tries one ratio, picked early by plain lines, one curve or break a part, no product, sum or chain, and two splits. So "matches the grid" in 41 and 46 says less than it seemed.
- **The bar on made tables:** at least 95% of what the fitted true form catches on the same rows. Each table under it gets a cause: menu, path, choice, fit, or noise.
- **A research session** (branch `claude/research-v07-dp-search-c589e7`) analyses a grid that holds every combination, tests each piece alone, then builds a guided search and hands back tickets or code.
- **Held until it reports and the user has decided:** 07, 08, 09, 10, 14 and 15, with 54, 55 and 57, and what waits for them.
- **Goes on:** 06, 13 and 31, already being built, and 53's checks. Then 26 and 45, which don't read the search's design. 34 waits, so that the research has the machine.

## D74 - What 53's moves bring, and what the tree search needn't have

Measured in [53](issues/53-the-moves-the-search-lacks.md), 2026-12-30, and computed again by separate code. The search is still held (D73): these figures go to the research, and what is built is the user's to decide.

- **The moves raise 46's plans from 64.8 to 78.4** of a possible 96.5 (+13.6, 6.5 to 21.4), on new seeds. At 5,000 rows it is 90.1, and with a yes in 2% 54.4. Something beyond a line was found in 0.8% of 600 empty tables, and anything in 3.2%.
- Most comes from flags that count together (+26.9 where they are planted) and from the rival without the column leaned on most (+37.5 on a failing meter). **The rival missed its mark,** since its tables rest on three draws of columns: the user decides. Without it the gain is +9.0.
- **Not mended:** four and six effects at once, rates three steps deep. Rates came out 2.7 lower (-6.1 to +0.9).
- **Order hardly matters** (D67): every effect first -0.2 (-0.7 to 0.1), both ways at every level -0.7 (-2.5 to 0.0), against taking what is worth more.
- **A cache of solved parts would have saved nothing** (D68, D70): of 859 branches none asked for the same rows with the same effects. Most tables split once or not at all.
- **The rising bar** (D66) would have refused 2 of 149 kept splits, one that helped by a point and one that hurt by five. It costs little and stays.
- **Wrong splits** in tables where every effect holds for all rows: 6 of 101 before, 1 with the moves.
- **D60 isn't met on real data:** Codex's loop is ahead on four of seven tables, by 0.1 to 1.6%. On Codex's own tables ours is ahead by 2.8 (0.8 to 4.3), and behind on 2 of 17 plans by one table each.

## D75 - Building stops until the search has its answer

The user, 2026-12-31: "If the fable session doesn't have a statistically compelling, non-hand tuned answer to solving its search optimization task, pause building the remaining tickets. Watch the fable session and check in on it to know when you can resume building the tickets."

- **Paused, all of them,** 26 and 45 too, though they don't read the search's design. Both were in their first phases: 26's tests were being written, 45's were written and its code had begun. Their worktrees `v07-26` and `v07-45` keep what was made, uncommitted.
- **What the maintainer checks the answer against,** sent to the research session the same day:
  1. *Not tuned by hand:* each constant of the search comes from a theorem, a draw on the table at hand or a measured null, or the results don't depend on it when it is halved and doubled.
  2. *Compelling:* on seeds no version has seen, with marks and code frozen before: 46's open plans in all eight cells, paired with 53's search and the fitted truth, at 95% or more of what can be recovered or with a cause for each miss; something found in at most 5% of 600 empty tables, rows that share a Unit among them; no worse than 53's on 01's plans and the seven real tables; its cost as rows and columns double.
  3. The maintainer computes the main figures again by separate code.
- **On 2026-12-31 it isn't met:** version 7 catches 99.2 of 99.7 at 5,000 rows with a number and 88.3 of 99.0 at 1,200 with a yes in 50%, on one table a plan that it was tuned on. False finds aren't measured, and several constants were picked by results.
- **Building starts again** when the checks are met and the user has seen it, or on the user's word before.

## D76 - The search is built from 53's

The user, 2026-12-31: "Incorporate whatever the fable session did in to the ticket plan, read the code it made, and replicate the results on this branch. Push forward with the development." This ends D73's hold and D75's pause.

The research session built a search from nothing against the answer key and put it to a run on tables no version had seen, with code and marks frozen first ([research 06, section 13](research/06-dynamic-programming-search.md)). The maintainer computed the main figures again.

- **Its own search isn't built.** Beside 53's it is level on 46's plans (+0.8, -2.3 to +3.7, 390 tables), 8.1 points behind on 01's, and over 1% behind on five of seven real tables. It held its false finds: 7 of 600 in noise.
- **53's search is the base** of 07, 08, 14 and 15: `53-scripts/moves.py` on `research/v07-53-moves`, by the steps in 53's section 10.
- **From the research's search, one move is carried over if it measures well:** its joined columns ([60](issues/60-the-deeper-joined-columns.md)), which lead by 9.1 on products. *Measured 2027-01-01 and not taken:* it gains on the hard plans and misses two marks of three by a little.
- **Not built:** a results cache (0 of 859 branches would have used it), two ways at a level (-0.7), a likeness that lets a Segment be passed over (no bound allows it), a rule that serves the better of two searches (+0.7, not shown), and the Segment map. This ends D67's two ways, D68's cache and D70's design. Their questions were worth asking: each now has a figure.
- **Kept from that design:** each level reads its own rows, the bar halves with each split, at most 8 in a path, and a made column is at most three steps long (D66). Steps that come to the same are made once (D71).
- **The gate for whatever is built** is that confirming run: marks written first, seeds no version has seen, 46's plans and 01's, empty tables with rows that share a Unit, and the real tables. 14 and 15 pass it before they are done. Its code is in [research/06-search](research/06-search/).
- **The rival without the column leaned on most** (53) goes in 15 as a second model beside the served one, named in the Report. Whether it may replace the answer waits for more draws.

## D77 - What judges a small table

The user, 2026-12-31: "I'll have to think about the small model issue seeing as that's where the biggest gains seem to be. Prediction accuracy seems to go up with the amount of validation rows so our mechanisms are fine but the random splits on the data are breaking our judgement mechanisms."

- **The size of it:** at 1,200 rows, 107 of the 121 hard tables under the bar were ones where Validation's 360 rows couldn't tell the answer key from the model found.
- **The first figures are the user's way** ([judges.py](research/06-search/judges.py)): with the same rows, five folds over Training and Validation tell a planted effect far more often than one Validation part, and are falsely sure less. The table is in [59](issues/59-what-judges-a-small-table.md).
- **What that doesn't show:** there the two models were fixed beforehand. In a search Training chose the step, so its rows may judge it only if the choice is made again without them.
- [59](issues/59-what-judges-a-small-table.md) measures it inside 53's search. **The choice stays the user's,** and 14 and 15 wait for it. Confirmation is left alone whatever is chosen.
- **Answered, 2027-01-01:** one Validation part stays the judge ([59](issues/59-what-judges-a-small-table.md#answer)). The user closed the research: "You're done here and you showed what I wanted to show." Training rows are the larger want on a small table.

## D78 - Power is asked once, at the final check

The user, 2026-12-31, in the research session: "Is Power used at all as a termination condition? If we don't have enough power, cut the node? We can accept this as a limitation of the data instead of our design if we can show the program works better with more data." Then: "go ahead and measure the power rule as a stop condition as a ticket. I want that to be default behavior", and "Make it a toggle flag."

- **[58](issues/58-power-as-a-stop-condition.md) measures it,** on and off over the same tables. It is a toggle, on by default. 15 builds it.
- **On by default was said before the first result:** at 5,000 rows it costs 0.7 points at a level of a half, and 5.0 at 80%. The user confirms or changes the default and the level once 10,000 and 20,000 rows are in.
- **A loss on small tables is accepted** as the data's limit ("That's fine if the power rule does that"). The loss at 5,000 rows is not covered by that.
- **20,000 rows are allowed for this ticket** ("Make a 20k row as well"), past the map's limit of about 10,000.
- **What the row-count trace says of D77:** Training rows are the larger want and Validation rows the smaller. From 1,200 and 360 rows, more of both bring 29.1 points, more Training alone 20.5, and more Validation alone 5.8. No solution is tuned for small tables: "let's not try too hard to create bespoke tuned solutions to small tables".
- **Decided the same night, at the final check only.** Asked whether to build the rule there and on by default, or to drop it, the user said: "Yes, final check only". The search is 53's, unchanged: no step and no split is stopped for want of power. Once, at the end, a model stands in place of the average only if the table had the level's chance of confirming it on Validation. Otherwise the average is served, and the Report says the rows are too few and about how many it would take. One switch turns it off.
- **Why, and what it costs,** the figures computed again by the maintainer: with nothing planted, a model is served on 1 table of 312 in place of 17. Recovery isn't raised: on 01's plans -0.4 (-1.4 to +0.4, 184 tables), so that mark was not met. With a true plain line a model is served on 255 of 288 in place of 265. Asked of steps and splits too, the rule loses 3.0 there (-4.8 to -1.4), so that form is not built.
- **The level is 80%,** chosen by the user the same night with the two side by side ("80%"). Neither is shown to recover more than the other. Only 80% stops a model far worse than the average.

- **Measured whole,** 2027-01-01: at 2,500, 5,000, 10,000 and 20,000 rows the final check at 80% changed no table of 400, and it costs no computing. 58 is done, and its steps are 15's.
- **Built now, as settings.** The user, 2027-01-01, in the research session: "Design the power rule, power rule only on last step, and the training/validation split as configurable parameters in the program setup and let's close this issue out. Make it a ticket, add it to the map near the front, and we can let the other session build it." [61](issues/61-enough-rows-and-the-split-as-settings.md) is that ticket: a switch and a level in the Run file, beside the split's shares, which are a setting already. It is built ahead of 15, which keeps it. The level becomes a setting, 0.8 by default, where it was a constant.
