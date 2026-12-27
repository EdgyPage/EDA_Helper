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
