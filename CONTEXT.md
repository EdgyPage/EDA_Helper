# EDA Helper

A workflow that takes a table of data in, runs the routine exploratory analysis and the
classic statistical models on it, and writes one Report whose every claim cites the Artifact
behind it.

## Language

### Workflows

**Workflow**:
An ordered list of steps that takes its start materials to one end goal: prepare, explore,
effects, periods, describe, experiment or forecast.
_Avoid_: pipeline, process, job

**describe**:
The Workflow that explores a Clean dataset with no Target, built from explore's steps: each
column's distribution, the missing values, how every pair of columns goes together, and groups
of similar rows, each described by how it differs from the rest. It uses Training by default.
A researcher can explicitly choose the whole population. Every finding is exploratory,
and Research opportunities suggest questions for a later explore run.
_Avoid_: survey (it reads as survey data), data profiling (profile is prepare's word)

**Exploratory data analysis (EDA)**:
The study of data quality, distributions and relationships among observed columns.
In **describe** it needs no Target. In **explore** it uses the Training part to examine
the data and how Predictors relate to each Target.

**EDA-only run**:
An **explore** run that ends after EDA, before feature engineering and predictive modeling.
The usual **explore** run continues through both.

**experiment**:
The Workflow that reads a designed experiment, built from explore's and effects' steps. Its
Objective names the Factors and the response Targets and declares at least one hypothesis.
All its rows test the declared hypotheses together, once, with no Split into Training,
Validation and Confirmation parts; anything not declared, such as another interaction or a
Segment, is exploratory.
_Avoid_: A/B test (one design of many)

**forecast**:
The Workflow that forecasts each named measure's weekly series (each week's sum, mean or count
of its rows) some weeks ahead. Seasonal
naive, the same week a year before, is the reference: another method is kept only where the
weeks show a pattern to carry forward and its Validation error is lower. The kept method is
scored once on the Confirmation weeks, and each forward week gets its interval, as expected,
never certain.
_Avoid_: prediction (a model's word for one row)

**Factor**:
A column the person assigned at random in an experiment, such as which page each visitor saw.
A claim about a Factor says the change in the Target goes with it, and opens with "Since
<factor> was assigned at random": that is the one setting where the assignment, not something
unmeasured, is what differs between the groups. Where the groups' sizes don't fit the plan, the
claim says so instead and gives only a difference between the groups.
_Avoid_: treatment variable, independent variable

**Sitting**:
One call of a run's `go()` that runs steps, from its start until it stops or finishes. A run
that stopped (at a Decision, a crash or a closed notebook) and carries on later does so in its
next sitting, and its Run summary marks each piece with the sitting that ran it: "sitting 1",
"sitting 2".
_Avoid_: session, attempt

**Objective**:
The question one run of a Workflow answers, with its Targets and any hypotheses stated before
the results are seen.
_Avoid_: goal, aim, purpose

**Confidence level**:
How often, over many samples like this one, an interval made the run's way holds the true
value: 95% unless the Objective sets another. Every interval in the run is made at it, and a
claim is judged at one minus it.
_Avoid_: certainty

**Declared hypothesis**:
A claim about a Target written into an Objective before the run sees its results. Only
declared hypotheses, and the Confirmation part's checks of them, can be primary findings.
_Avoid_: prediction, guess, assumption

**Checked on Confirmation**:
A score the run measured again on the Confirmation part, for what it picked itself on the other
parts: explore's chosen model and each other family's best on the Leaderboard, describe's
strongest pairs. An exploratory claim: the run did the picking, so the check is never primary,
though no picking saw those rows; only a declared hypothesis's check is.
_Avoid_: confirmed model, confirmatory score

**Study**:
The folder for one business problem: its Raw data (in `raw/`), Clean datasets, Causal graph,
Objectives, and every run's Run file, Report and Data packet.
_Avoid_: project, analysis, workspace

**Run file**:
The one file that holds everything about one run of a Workflow: its Objective, inputs,
settings and Decisions. Both its Workflow notebook and the Dashboard edit it.
_Avoid_: config, settings file, parameters

**Checkpoint**:
What a step of a run saves of its work, so a run that stops, crashes or has its inputs changed
resumes at the first step whose saved work no longer matches. The steps after it run again too,
except those that nothing changed for when only the Run plan is made again. A long step resumes
after its last saved Target or model.
_Avoid_: backup, snapshot, cache

**Workflow notebook**:
The Jupyter notebook a person runs a Workflow from, one per Workflow. It reads and edits a Run
file, and runs the Workflow on it.
_Avoid_: script, template notebook

**Dashboard**:
The offline HTML page a person edits a Run file from, and draws a Causal graph in. It exports
an edit the Workflow notebook reads; it runs nothing itself.
_Avoid_: control panel, editor, UI (and never the Report)

**Take-away Dashboard**:
A run's own Dashboard, one HTML file with the run's inputs inside (its Run file, column names
and types, its Proposals' sentences and numbers, never a data row), written into the run's
folder to carry to another computer, edit there, and bring back the one edit file it saves.
_Avoid_: dashboard packet, take-away packet (packet is the Data packet's word)

**Lineage**:
The record of every step that made a final Predictor from its Raw data columns (a cast, a
cleaning, a transform, a combination, a pruning, or leaving it as it was), each with its
reason, the Artifact that is its evidence, and the Decision that accepted it. Part of honesty:
a Report cites it for every Predictor it uses.
_Avoid_: history, provenance, audit trail

**Leakage**:
A Predictor that carries the answer rather than explaining it: one that predicts its Target
almost alone, an identifier that predicts it, a date recorded after the outcome, or a column a
child of the Target's Node measures. explore's Run plan proposes leaving the first two out;
effects refuses the last two. The leakage audit is the Run plan's check for it.
_Avoid_: data snooping, target leak

### Segments

**Segment**:
A group of rows the Toolbox analyses apart from the rest, made by a category × time
grouping, a supervised split, or grouping rows that are alike.
_Avoid_: cluster, cohort, subgroup, slice

**Grouping column**:
A category column the Run file names, each of whose values makes one naive Segment, such as a
site column.
_Avoid_: axis, dimension, cluster column

**Lead**:
A Segment to investigate because all models with Segment tables miss by measurably more
there than overall (for a yes/no Target, by more than their own chances would give), or because adding interactions reduces one model's median miss there
and closes at least half its gap with the overall median miss. In explore the shared gap
check uses the top five models on each Validation Leaderboard, or all if fewer, and needs
at least two models.
_Avoid_: blind spot, anomaly, problem area

**Unusual rows**:
Rows whose Predictor values rarely occur together, such as unusually large orders from a
site that usually handles small orders. Large orders and orders from that site may each be
common on their own. These rows form a Segment the Report can describe and score on its own.

### The two stages

**Raw data**:
The data as it leaves the database: every value a string, in CSV files or zips of them.
_Avoid_: source data, input data

**Preparation**:
The stage that reads Raw data, shows what it holds, and makes Proposals to cast, clean and
transform it, until the person is satisfied and exports a Clean dataset.
_Avoid_: cleaning, preprocessing, ETL

**Clean dataset**:
The typed, cleaned data Preparation exports, together with the record of every Decision that
made it. The only data Analysis reads.
_Avoid_: processed data, prepared data, final data

**Batch folder**:
A subfolder of a Study's Raw data that Preparation reads as one batch, named in the Run file.
_Avoid_: split folder (that word belongs to the Split)

**Chunk**:
Some of the rows of one Raw data source, read at a time; a Cleaning script cleans one chunk at
a time and never sees the whole source.
_Avoid_: fragment

**Split**:
The three parts a Clean dataset is divided into before any Analysis: the **Training part**
models are fitted on, the **Validation part** models and Segments are judged on, and the
**Confirmation part**, reserved for independent checks. A Split is never made at plain random. A run reads the
Clean dataset through its Split, except in an experiment, a forecast or an explicit
whole-population describe run.
_Avoid_: test set, holdout, train/test (a "test" is a statistical test)

**Data stability**:
The Report Topic that shows how distributions change across populations or over time.
Each comparison names the populations it covers.

**Process performance**:
The Report Topic that uses control charts to examine whether a process is stable
and capability measures to assess how well it meets specification limits. With no
specification given, it says that capability wasn't measured.

**Moving range**:
How far a week's mean on a control chart is from the mean of the week before. The chart's
limits come from these distances. A week that follows a missing week has none. One
outside its limits is a jump: the two weeks differ by more than neighbouring weeks usually do.

**Stratum**:
One group the Split keeps in proportion across its three parts, such as a site in a month.
Each row carries its stratum's weight, so scores over all rows count each stratum fairly.
_Avoid_: bucket

**Buffer**:
The rows the Split leaves out beside a held-out block of time, so no model is judged on days
next to the ones it learned from.
_Avoid_: padding, cushion

**Derived set**:
A versioned set of columns that one run made for a Clean dataset, row for row, and that is read
beside it. It holds, for example, a Period column, or the columns explore read from other datasets
by their **Links**.
_Avoid_: added columns, features

**Cleaning script**:
A one-off Python file the person writes, from the Toolbox's template, to fix what Proposals
can't in one Raw data source, such as its own null markers. Preparation runs it and records it
in the Clean dataset's Lineage.
_Avoid_: preprocessing script, fixer

**Analysis**:
The stage that reads a Clean dataset and studies each Target: collinearity, effect sizes,
tests, models and Periods; or, in describe, the columns themselves, with no Target.
_Avoid_: modelling stage, EDA (for this stage alone)

**Data quality rule**:
A check a person writes in a prepare run's Run file that each row must pass, comparing columns
or numbers, such as `end_date >= start_date` or `0 <= discount <= 1`. A row that fails is left
out, with a count, or the run refuses, as the rule says. A row with a blank in a column the
rule checks passes it.
_Avoid_: validation rule (Validation is a part of the Split), data constraint

**Fill**:
How a Predictor's missing values are given a value for fitting a model and predicting with it:
the mean, the median or the mode for a number, or missing as its own level for a category,
each worked out on the Training part only. Beside a filled number Predictor the model gets a
missing indicator, one more Predictor marking which rows were filled, where it varies on the
Training rows the model reads. A fill never changes the Clean
dataset. The tests, effect sizes and effects models read observed values only, leaving out
rows with a missing value, so their n can be smaller than a model's.
_Avoid_: imputation method, replacement value

**Filled value**:
A value a fill put where one was missing. It is never counted as observed: a model score's n
(the rows it was worked out on) says how many of them hold one ("n = 196,400 rows (8,210 with a filled value)").
_Avoid_: imputed value, estimated value

**Missingness**:
Which rows a column's values are missing on, read as data in its own right: prepare shows the
most common patterns of columns missing on the same rows, and explore measures whether the rows
missing a Predictor differ in the Target from the rows that hold it, since a gap means the
missing values aren't scattered at random and a fill or a dropped row changes what the run sees.
_Avoid_: missing data mechanism

**Proposal**:
A change the Toolbox suggests, with the evidence for it: a cast, a dropped column, a
transform, a pruned Predictor, a model.
_Avoid_: suggestion, recommendation

**Decision**:
The person's answer to a Proposal (accept, change or reject), written in the run file and
kept in the record.
_Avoid_: choice, override, setting

### Time and cause

**Period**:
A span of time whose Predictors are distributed differently from the spans beside it, such as
the weeks after a staffing change. A Period need not follow a season or recur, and data may
have none.
_Avoid_: season, regime, window, segment

**Period set**:
The Derived set a periods run writes, holding its Period column, such as `periods-weekly-2`.
_Avoid_: period file, period columns

**Recurrence**:
The Topic that examines whether a pattern found in earlier observations also appears
in later observations. A periods run keeps the Confirmation part unopened.

**Causal graph**:
A drawing of which business quantities the person believes cause which, with Raw data and
Clean datasets attached to the Nodes they measure.
_Avoid_: DAG, causal diagram, model graph

**Node**:
One business quantity in a Causal graph. In an explore run that names a graph, a column can predict
the Targets of its own Node and of the Nodes downstream of it, and nothing else. In the Report's
section on what each Node adds in turn, a Node stands for one dataset.
_Avoid_: vertex, variable

**Exposure**:
A column of a Node whose effect on the Target an effects run estimates by moving it.
_Avoid_: treated column

**Modifier**:
A column settled before an exposure that the exposure's effect may depend on, such as a
supplier's grade, where oven temperature changes scrap more for one grade than for another. The effect differing between
its groups doesn't say that changing the modifier would change the effect.
_Avoid_: moderator, effect modifier

**Visit**:
One of a Unit's events at a Node, such as one inspection of an order. An effects run can read
how many visits a Unit made before its outcome, and whether it made any.

**What-if analysis**:
The Topic that compares the estimated outcomes of requested scenarios, including
the uncertainty and causal assumptions behind each estimate.

**Sensitivity to assumptions**:
The Topic that shows how findings depend on the assumptions or analytical choices
examined by a run.

**Markov blanket**:
Once you know the values of this set of columns, the remaining columns add no information
about the Target. A search in the data tries to find such a set with no
unnecessary columns. In a Causal graph, the blanket includes Nodes with arrows pointing into
the Target (its parents), Nodes that receive arrows from the Target (its children), and
those children's other parents.

**Bayesian network**:
A model of a Causal graph that describes how likely a Node's values are given the values of
its parent Nodes.

**Drift**:
A change in the distribution of Predictor values between parts of the Split or over time.

**Time to event**:
How long each Unit waits from its start until an event happens, such as an order until its
delivery. A Unit whose event hasn't happened by the end of the data is counted as still
waiting (censored), never left out.
_Avoid_: survival time, lifetime

**Unit**:
One thing followed through the Nodes of a Causal graph, such as an order, a shipment, a
customer or a site, whose outcome is a Target at the last Node. A Unit may hold many rows.
_Avoid_: entity, case, record, item

**Unit key**:
The identifier that names the same Unit in every dataset that tracks it.
_Avoid_: ID, join key, primary key

**Link**:
One or more key columns two datasets share, matched exactly as written, that say which rows of
one belong to a row of the other. The Run file names it; the default is the **Unit key**. explore
reads Predictors by it, and effects its Nodes.
_Avoid_: join, relationship, foreign key

**Known-at**:
The time a row's values became known, read from the column the Run file names, else the
dataset's end time where a **Causal graph** names one, else the date prepare split it on, else
its first date column. In effects, the date a **Node** attaches counts too where it is later and
the Run file names none. Only rows known strictly before a Target row's cutoff, its outcome
time or an earlier time the Run file names, are read for it. Where the two share a day and one has
only a date, with no hour, the order isn't known: the row is read, with a warning.
_Avoid_: as-of time, valid time, load time

### A run and what it writes

**Target**:
A column a run explains or predicts. An explore, effects or periods run has at least one, and
a describe run none; each Target is analysed on its own, against the Predictors offered for it.
_Avoid_: response, dependent variable, label, y

**Best level**:
The level of a category, such as one site, whose Target result is best in the direction the
Objective calls good, against which every other level is compared. A level the comparison can't
tell from it is **tied for best**.
_Avoid_: top performer, reference level

**Most consistent**:
The level of a category with the smallest raw spread in its Target, its standard deviation
as measured, with an interval at the run's Confidence level. A level whose interval overlaps the
smallest's is tied for most consistent.
_Avoid_: most stable, least variable

**Shuffle test**:
A test of whether a relation beats noise: the measure on the real rows against the same measure on
copies whose Target (or Predictor) is shuffled, whole Units, and a Predictor's one-hot columns or a
cluster of closely correlated Predictors, moving together. It can also shuffle the rows inside each
Unit, which tests a relation that lies within Units. Its p is (1 + the copies at least as
good) / (copies + 1), and it keeps the relation where p is at most alpha.
_Avoid_: randomization test

**Target gate**:
The check made on a Target before the guided search: a shuffle test of whether a linear fit or the
nearest-neighbour fit beats the baseline on the Validation part. With a Unit key it is made twice,
with whole Units swapped and with the rows shuffled inside each Unit. Where neither shows clear
evidence, the Report warns that the evidence was weak, and the search runs anyway. The gate can miss
a relation, above all one held by a pair of Predictors on few rows.
_Avoid_: noise filter, screening test

**Predictor screen**:
A quick reading of a Target's Training rows that keeps the Predictors with enough evidence, before
any model is fitted: the test grid's own tests, mutual information, ReliefF or stability
selection. It judges each Predictor whole, a category as one Predictor, and gives a list with the
evidence for each.
_Avoid_: filter method

**Predictor record**:
What a run found of every Predictor offered for one Target, a row each, whether or not the chosen
model reads it: its relation to the Target on its own, whether adding it to the others improved
prediction, and which fitted models relied on it. The chosen list is the list of Predictors the
chosen model reads. Each Predictor it leaves out is classed as noise, a redundant Predictor,
interaction-only or uncertain, with the evidence.

**Redundant Predictor**:
A Predictor that showed a relation to the Target on its own, left out of the chosen list, which holds a
near-copy of it: a Predictor associated with it at 0.8 or more, or at -0.8 or less.

**Interaction-only**:
Said of a Predictor that doesn't show a relation to the Target on its own but does together with
another Predictor, its partner, by a shuffle test of their interaction information.

**Interaction information**:
How much two Predictors tell about the Target together, beyond the sum of what each tells alone.

**Shift and spread reading**:
Each level's place on two measures side by side, whether it is best (or tied) and whether it is
the most consistent (or tied): Benchmark when both, Erratic best when best but not consistent,
Steady but off target when consistent but not best, Improvement candidate when neither.
_Avoid_: quadrant, performance matrix

**Predictor**:
A column offered to explain a Target.
_Avoid_: feature, independent variable, input, x

**Rote feature**:
A Predictor made by a standard transformation for a column's type, such as the month of a
date or a category's frequency.

**Zero flag**:
A Predictor beside a number column that is 1 where the column is zero and 0 elsewhere, a missing
value included. The search offers it, and the number itself stays.
_Avoid_: zero indicator, zero dummy

**Median flag**:
A Predictor beside a number column that is 1 where the column is above its median on the Training
rows and 0 elsewhere, a missing value included. The search offers it, and the number itself stays.

**Flags together**:
One category made from two or three flags that count only together, with a level for each way they
meet. A flag here is a yes/no column, or a number cut in two.

**Interaction feature**:
A Predictor made from two Predictors together so a model can represent their joint
relationship with the Target, such as how the relationship with order size varies by site.
Neither Predictor needs to relate to the Target on its own.

**Location**:
A place a row names by a latitude and a longitude column paired together. A Location is read
only through features made from it, never as its raw coordinates.
_Avoid_: coordinates, geo point

**Grid cell**:
The square, about 50 km on each side, a Location falls in, used as a category.

**Location cluster**:
One of a few groups of a Location's places, each around a centre, that a row's place is
nearest; used as a category.

**Artifact**:
A file a run writes that holds one result: a table, a plot, or a test's output.
_Avoid_: output, result file

**Replay script**:
A Python file in the Data packet that makes one model and its scores again without the Toolbox,
from the Raw data and the run's choices, and compares them with what the run published. A
script of an effects run makes one Target's estimates again, and a script of an experiment makes
its estimates, each script listing which. A run of forecast, periods or describe has one script,
which makes its numbers and tables again, and forecast's also forecasts on from newer weeks. Where the run doesn't say which Raw data rows a Clean
dataset came from, these start from that Clean dataset. It holds the steps in order, and calls the functions in its Functions
file. Its verdict is one of three: matches, doesn't match, or not reproduced, where it couldn't
go on. It carries on past anything that differs. The Toolbox writes it and never runs it.
_Avoid_: export script, verification script

**Predicting script**:
A Python file in the Data packet that predicts new rows with one saved model without the Toolbox.
It opens the model's weights and never fits. It writes the new rows again with the prediction,
whether each is outside what the Training rows held, and what to know about it.
_Avoid_: scoring script

**Functions file**:
The Python file beside a Replay script or a predicting script that holds the functions it calls.
A Replay script's also holds the published numbers and the comparison with them. The script can't
run without it, and a reader can skip it.

**Recipe**:
The JSON file a Replay script or a predicting script, with its Functions file, is built from: the
steps in order and the versions the run used. A Replay script's also holds the published numbers,
and a predicting script's what each step learned on Training rows. It holds no row of the data, and
the same recipe always gives the same two files.

**Report**:
The findings of one run, organized into Topics. Every claim cites an Artifact.
_Avoid_: notebook output, dashboard (that word means the Dashboard)

**Report overview**:
The run's `overview.html`. It opens with the Principal findings and warnings, then an index
of Topics by name. Each entry links to a completed Topic or explains its status. The
Study's `overview.html` lists runs.

**Principal finding**:
A claim about the data, in plain words, with one number and its interval, that a Report
overview leads with. A run leads with three to five; one with only one or two shows them and
says why so few; a run with nothing to claim says so.
Row counts, test statistics and a model's rank alone are not findings.
_Avoid_: key finding, highlight

**Consistent**:
One of the four words, with different, measured and not checked, for how sure a
Principal finding is, from the rows set aside for checking: the Split's Confirmation part,
which none of the run's choices were made on. A finding is consistent where its Workflow's test
on those rows agreed with its claim, and different where the test went against it. An
effect's estimate, made again on those rows, is consistent where the interval of the two
estimates' difference holds zero, which a wide interval does easily. It is different where that
interval leaves zero out, and the line says whether it is smaller, larger or of the other sign,
and by how much. A Lead's Segment is scored again with the model that was best overall: it is
consistent where the interval of that model's 90th-percentile error on the Segment's rows set
aside lies wholly above its 90th-percentile error on all the rows set aside, and different where
the interval lies wholly below. Measured means those rows gave a number for the finding, with no
such test; not checked means the run didn't read those rows for it, and says why.
A how-sure line opens with these words, except where the claim's interval and the check's both
hold zero: it then says only what those rows gave. Decide groups the findings under them.
_Avoid_: held up, did not hold up, confirmed finding, verified finding

**Analytical scope**:
The work a researcher chooses to run, such as EDA alone or a full explore run.

**Reporting scope**:
The Topics a researcher chooses to present from the available findings. This choice
preserves the underlying analysis and the warnings needed to interpret those findings.

**Export scope**:
The Topics a researcher chooses to share, together with the evidence needed to
verify their findings.

**Report snapshot**:
A named copy of the run's latest publication, including notes and supporting evidence,
kept across revisions. A separate rebuild leaves the publication unchanged.

**Topic**:
A part of a Report that answers a distinct question a reader can investigate on its own.
It includes the context, methods, limitations and evidence needed to understand the answer.
Comparing the models a search tried is one Topic, even when it spans several pages. A Topic
is found by its short name, such as Model checks; its question says what it is for.

**Headline**:
The sentence that opens a section of a Topic and states what the section found. A section
with no single finding, such as the Run plan, keeps a plain label instead.
_Avoid_: title, takeaway

**How we know**:
The part of a section that holds its method, its caveats and its Source line, folded beneath
its findings so a reader opens it only to check them. Each figure keeps a How we know of its
own beside its graph, folded the same way: the graph's method and its Source line.
_Avoid_: fine print

**Report view**:
One of the ways a Report page is shown, by how deep the reader goes: Brief, Decide or
Evidence. A view chooses what is shown, folded and in what order; every view holds the same
Principal findings, and every warning beside each finding it shows. A link can name the view
it opens in.
_Avoid_: persona

**Before and after preparation**:
The Topic that compares the original population with the population retained after
Preparation and shows how the distributions and composition changed.

**Population structure**:
The Topic that describes groups of similar observations, what distinguishes them
from the rest of the population and which observations are unusual.

**Research opportunities**:
The Topic that connects exploratory findings to candidate Targets and hypotheses
for a later study.

**Hypothesis tests**:
The Topic that brings together the results for the hypotheses declared before analysis.
A declared test can use all eligible observations in an experiment.

**Model checks**:
The Topic that examines whether the assumptions behind the findings are reasonable.
Warnings also accompany the findings they affect.

**Graph checks**:
The Topic that tests whether the observed data contradict what the person's Causal
graph assumes, such as two Nodes it draws unconnected that move together.

**Forecasts**:
The Topic that presents each future estimate alongside its prediction intervals.
Readers can find the same series by measure or by group.

**Segments where models miss**:
The Topic that compares models' misses across Segments and shows where the models with
Segment tables share a gap that suggests a Lead.

**Proposed causal graph**:
The Topic that shows the person's Causal graph and the causal relationships it assumes.

**Patterns over time**:
The Topic that shows what patterns and cycles appear over time.

**Factor interactions**:
The Topic that shows how each Factor's effects vary across the levels of other Factors.

**How this run decided**:
The Topic that shows the Run log in every Workflow's Report: the model picked for each Target and
what was left out, with who decided and why, then the whole log with its filters and each Model's
life. It adds nothing to the log, and says what the log doesn't hold.

**Model's life**:
Every row of the Run log that names one model, by its identifier, in order: from its first fit to
what became of it, after its settings and its scores in words. A Leaderboard row and a Model card
link to it.
_Avoid_: model history

**How this run ran**:
The Topic that shows the run's Run summary in every Workflow's Report: how long each step
and each sitting took, the steps' Targets, model fits and search stages, the peak
memory, and the Run plan's estimate beside the time taken. It cites the full Run summary in
the Evidence library and names nothing of the computer.

**Evidence library**:
The part of a Report where readers can inspect the full Test ledger, Lineage, methods
and Run summary across Topics. It also holds the Model cards for fitted models.

**Potential exposure**:
An earlier Report made held-out findings available to a researcher. This alone does
not establish whether the researcher read or used them.
Exposure can carry across versions of a Clean dataset within a Study when observations
overlap and the findings concern the same Target or related variables.

**Data packet**:
The `packet/` folder of supporting evidence, including the Artifacts a Report cites
and the data behind graphs. A shared Report also needs its overview and linked pages.
_Avoid_: artifacts folder, output folder, bundle

**Trace**:
The Data packet's `trace.json`: each of its files' hash and the step that made it, and what
each step was given, which can be more than it used, back to the hash of each Raw data file.
The Lineage says how a column was made; the trace says where a file came from.
_Avoid_: provenance, audit trail, manifest

**Run log**:
The Data packet's `run-log.csv`: one row for each decision a run logs, step after step, with who
decided it (the person, wherever their answer or the Run file settled it; the Toolbox, where it
chose without asking), why, and for a model what a script needs to make it again. In every Workflow it holds
the Proposals and the person's Decisions. The rest goes by the Workflow:
- explore: what the models read, the search's choices and what became of each model.
- prepare: each column's type, what each Cleaning script changed, each column made or left out, how
  many rows were left out for each cause, and how the Split was drawn.
- effects: each Causal graph read, what each estimate holds fixed, and each estimate and test, or
  why there is none.
- experiment: the design, the randomization checks, each Target's model with its effects and tests,
  and each Factor's levels compared.
- forecast: each weekly series, the weeks held out, each method's score with the one kept, and its
  score and first week ahead.
- periods: each search, the Periods found and whether a test kept them, each change between
  Periods, and each Lead or why a group isn't one.
- describe: the columns read, each measure's distribution, how the pairs were ranked, each pair the
  Report leads with, and what was left out.

It holds no row of the data,
but it can hold levels of a category, where a script needs them. The run only adds rows, and a new
row can replace an earlier one. A Recipe is made from it.
_Avoid_: history, audit log, run journal

**Logged action**:
What a row of the Run log says was done, such as `model_dropped`. The Data packet's
`run-log-actions.csv` says what each one means, who can take it and what its parameters hold.
_Avoid_: log event, log type

**Model number**:
The number a fit takes as it begins, from 1 across a run's Targets, in the order the fits begin:
each model of the leaderboard, each fit the search compares and each that only helps, one that
fails among them. A run that stops and goes on gives the numbers one sitting would have; one that
goes on after a Decision or a changed Run file keeps its numbers and takes the next ones. The Model
card and the leaderboard give it beside the model's **full name**, which says in plain words what
was fitted. A model's saved file, its weights and its scripts are named by it: `model-7.pkl`,
`model-7.py`. A run from before 0.7 has none.
_Avoid_: model version, fit ID

**Register**:
Every fit of a run by its Model number, in the Data packet's `model-register.csv`: its full name,
what it read, its scores, whether the run kept it (gave it a Model card), what decided that,
and a hash of what was fitted, the same in two runs of one version that made the same fit. It is
made from the Run log. Fits that are part of another result, such as the two ends of a
prediction interval, have no number and aren't in it. A fit that the run's models no
longer use since a change of the run no longer **stands**, and the Register says so.
_Avoid_: model list, model index

**Performance log**:
Every model of an explore run side by side, in the Data packet's `performance-log.csv`: a row for
each fit and each set of fits, on each part of the Split it was scored on, with its measures, its
gain over the baseline and over the all-rows model, and its signal recovered. It is made from the
Run log, and it chooses no model.
_Avoid_: results table, model log

**Signal recovered**:
How much of the predictable part of a Target a model predicts. No model can predict the noise, so 100% is
the truth and not a perfect score. Where the truth is known, as on a made table, it is measured.
On a user's data it is an estimate, given two ways: the **share of the best found**, an "at most",
and the **share of the ceiling**, a range, only where enough rows repeat the same Predictor values.
_Avoid_: explained signal

**All-rows model**:
The model that a Target's first Branch, every row, ends with. Where the rows are split by a category,
it reads that category too, and each category's own model is compared with it on the same rows.
_Avoid_: global model, pooled model

**Set of fits**:
A Target's whole answer: which fit serves each Branch, by its Model number, and which serves a row
no Branch does. It has an id, such as `order_value-set-1`, and two sets can share a fit.
A search with no split has one Branch, of every row, so its set is one fit.
_Avoid_: model group

**Model identifier**:
The older name that tells a run's kept models apart, such as `order_value-ols-full`: a model's
Target, its kind and its set of Predictors. The Run log, its Model card (`model_id`) and the
leaderboard's table hold it, and what takes a Model number takes it too. The leaderboard's `model`
column labels the same fit `ols (full)`.
_Avoid_: model key, model code

**Article**:
The layout every page the Toolbox writes shares: a contents rail beside the page's sections.
_Avoid_: template, theme

**Citation chip**:
The small link a Citation is drawn as in a Report, which shows its Artifact's title, graph
and caption under the mouse or the keyboard.
_Avoid_: badge, tag, footnote

**Citation**:
A claim's link, in the Report, to the Artifact that backs it. Never a reference to a paper or
book.
_Avoid_: reference, source

**Test ledger**:
The appendix of a Report listing every test the run made, whether its result is shown or not.
_Avoid_: log, audit trail

**Model library**:
Every model the Toolbox can fit, each with the Targets it fits, when it runs and what it costs.
A Run file chooses from it which models a run fits.
_Avoid_: model zoo, catalogue, model list

**Family**:
The kind of model a model is, such as linear models, forests or boosted trees, which the Model
library names for each model. Fits of one kind, such as a full and a pruned fit, share it.
_Avoid_: model type, model class

**Leaderboard**:
The ranked list of fits compared for a Target, best first on the Validation part. It shows
each fit's family, stage choices and score interval. It marks fits tied with the overall
winner and identifies the best fit in each family. The winner and the best fit from each
other family represented in the displayed slots are Checked on Confirmation. The Report
shows ten slots by default. In the guided search, the plain fit is checked too.
_Avoid_: model table, scoreboard

**Size group**:
Models whose fits read a like number of Predictors: 1-2, 3-4, 5-8, 9-16, or 17 or more. The
Report compares each group's best model with the best overall.

**Smallest list**:
Of the Predictor lists one model was scored on, the one with the fewest Predictors whose loss is
within one standard error of that model's best. The Report shows it, and it is never the pick.

**Guided search**:
An ordered comparison of ways to prepare Predictors and fit models for a Target. Choices
made on the Validation part carry forward into later stages.

**Branch**:
In the guided search, the rows, columns and models one search of a Target may use. The first
branch is every row. Where the Run file's `suite.routing` names a category column, each of its
categories, and the rows with none, is a branch under the first. One with too few rows has no
search, and the all-rows model serves it, where it learned from such rows. A decision tree's own branches are the tree's, and are called so.

**Move**:
In the guided search, one way to change what a model of a Branch reads, such as leaving out the
rote features or straightening skewed columns. It offers options, and the search compares them in
a Stage.

**Stage**:
In the guided search, one comparison of options for a fitting choice, such as which
Predictors to offer. It starts from the choices made in earlier stages.

**Round**:
In the guided search, a step that only takes something out: a model or a Predictor. The
Run file's `suite.rounds` says how far they go. Successive halving, which drops options as it gives
the rest more rows, also has rounds: call those "halving rounds".

**Cycle**:
One pass of the whole guided search. A Target is searched again, in a next cycle, only where the
rounds took out Predictors.

**Preparation**:
In the guided search, how a model reads its number columns: as they are ("as_is"), which a model
that scales then scales by their mean and spread, or with each skewed one straightened first by a
power, such as a log ("straightened"). Each of the seven models that have the choice makes its own.
_Avoid_: normalization

**Stand-in model**:
A model used to compare a stage's options on the Validation part. For example, a stand-in
can compare two ways to fill missing values, and another model can use the chosen method.

**Plain fit**:
A fit using the run's ordinary settings, made before any guided search. On the Confirmation part it
is scored beside the search's winner.

**Variant**:
A fit made with a different choice from the plain fit, such as a different way to fill
missing values, a different set of Predictors or a different class weighting.

**Search plan**:
The part of the Run plan that shows each search stage's options, planned fits and share
of the planned operations.

**Budget**:
The number of minutes used to plan the guided search. Each Target's search has all of it, read
as a number of fits: 60 for the default 20 minutes, in proportion for others, on every computer.
The search warns if it exceeds the budget and continues.

**Model card**:
The written record of one fitted model: its Predictors in order and how each was made, its
formula or rules where it has them, its settings and seed, so the model can be rebuilt and used
on new data after the run.
_Avoid_: model file, saved model, model summary

**Model weights**:
The numbers a fitted model predicts from, such as a regression's coefficients, a tree's splits
and answers, or the rows k-nearest neighbours keeps. A run writes them beside the saved model as
two files that open without the Toolbox. A row's weight is something else: how much that row
counts in a fit or a score, such as its Stratum's weight.
_Avoid_: weights alone, where a row's weight could be meant

**Graph menu**:
Every kind of graph the Toolbox draws, each with the column types it takes, so that only a
graph that fits the data can be asked for.
_Avoid_: chart gallery, visualization library

**Graph request**:
One graph a person asks a run's Report for, from the Graph menu, drawn from what the run read
without running any step again.
_Avoid_: custom plot, ad hoc chart

**Graph gallery**:
An index of the graphs requested for a run. Each graph also appears in the Topic
that explains its context.

**Model curve**:
A graph that shows how a fitted model's predictions change as one Predictor varies.
For example, the graph tries each order size on the same sampled orders, keeping each
order's other values fixed. It shows the average at each size and draws individual
prediction lines for selected orders from the sample.

**Source line**:
The line saying where a graph or a section's result came from: the run, the data and its
versions, the columns, the rows drawn and left out, and the step or Graph request that made it.
It is folded last in How we know, in small monospace, and a graph's SVG holds it too. For a
graph drawn for a tested claim, it names the test and its Test ledger row.
_Avoid_: provenance, footnote, lineage (that word is for Predictors)

**Prediction interval**:
A range around a prediction for a number Target. A 90% interval for delivery days aims to
include the observed delivery time for about 90 out of 100 comparable new orders.

**Prediction set**:
A group of possible classes for one prediction. A 90% prediction set aims to include the
observed class for about 90 out of 100 comparable new rows.

**Analyst note**:
Text a person writes under a section heading in the run's `notes.md`, shown as theirs
in the next publication and never cited as evidence.
It stays with the same analytical section when the heading or page changes. What a reader
writes on a published page is a Reader note.
_Avoid_: comment, annotation, commentary

**Reader note**:
What a reader writes on a page of a published Report, on selected text or a heading, graph,
table or Model card. It is kept in the reader's browser and in the file they save, and never
changes the Report, unlike an Analyst note, which is part of it.
_Avoid_: comment, markup, annotation

**Run summary**:
The record of how long each step of a run took, when it started and ended, the memory it used
and the work it did, beside each method's stated cost. It keeps every sitting's lines, and a
long step's lines for each Target, model fit and search stage, each written as it ends. It
also records Report coverage, size, Artifact reuse and generation cost. It holds nothing that
identifies the computer. How well the models did is in the Performance log.
_Avoid_: timings, benchmark

**Progress line**:
One line a run prints while it works: the time, the step, the Target and how far along, such
as "[02:14:07] models · order_value · knn (full) fit 9/14 (41 s)". Each is a line of the Run
summary too: a run prints no progress it doesn't record.
_Avoid_: log line, status message

**Runtime profile**:
Measured runtimes for comparable Workflows, recorded with their data sizes, run settings and
a named baseline for estimating runtime as a multiple of that reference.
It distinguishes analytical work, graph generation, Report assembly and evidence verification.

**Reference machine**:
The computer used to measure the Runtime profile. The Toolbox ships the rates from that
profile and names none of the computer's hardware. A first run's Run plan uses those rates
to estimate its time. For example, “about 3 hours on the reference machine (1 to 6 hours)”
shows the spread across measured runs. A slower or busier computer takes longer.
The Study's own finished runs replace the shipped rates.
_Avoid_: the benchmark machine, the dev computer

**Operation**:
One basic calculation, as a method's stated cost counts them: a rough count of work from the
cost's formula (its big O, such as n·p² for n rows and p Predictors), not an exact one. A Run
summary gives each piece's count in millions or billions, such as "2.4 billion operations",
beside its seconds.
_Avoid_: work unit, unit of work (a unit is the Unit, or what a Target is measured in)

### What ships

**Toolbox**:
The folder of Python a person pastes onto a work computer and runs, `eda_helper/`.
_Avoid_: package, library, module (for the whole)

**Statistics guide**:
The document shipped beside the Toolbox that explains each test, transform and model a Report
can use, written for a reader at Six Sigma Green Belt level, explaining more the further an
idea lies past it.
_Avoid_: glossary (that word means this file)

**Copilot files**:
The instruction files shipped in `copilot/`, which a person loads into Microsoft Copilot on
the work computer so it can help them run the Toolbox.
_Avoid_: prompts, agent files

**Types form**:
A short table Preparation writes, one row per column with its proposed type and a few example
values, made to be pasted into Copilot instead of data rows.
_Avoid_: schema, data dictionary

**Run plan**:
The list of what a run will make, by Target, Grouping column and Period, with checks on
each column's role, shown and decided before any of the suite runs. An estimate based on
earlier finished runs covers the work the Run plan could count.
_Avoid_: preview, dry run

## Relationships

- A **Study** holds many **Objectives**; each run of a **Workflow** answers one **Objective**
  and writes one **Report**. Only its declared hypotheses, and the Confirmation part's
  checks of them, are primary findings; everything else the run finds is exploratory.
- A **Period** is found in the data or named by the person, or left out: by default a dataset
  is one **Period**, and no run needs Periods.
- A **Workflow** runs its full list of steps unless the person explicitly chooses an
  **EDA-only run** in **explore**. The **Objective** frames the results.
- An Analysis run's suite waits on a **Decision** about its **Run plan**; a **Run plan**
  that refuses a column's role is never accepted by the take-every-Proposal shortcut.
- A **Lead** is followed up outside the Toolbox, by qualitative research; what it finds may come
  back as new **Predictors**.
- Every **Workflow** but prepare reads a **Clean dataset**. "Preparation" is the prepare
  **Workflow**; "Analysis" is any of the other four.

- **Preparation** reads **Raw data** and exports a **Clean dataset**; **Analysis** reads only
  a **Clean dataset**. Both stages make **Proposals**, and nothing changes until a
  **Decision** accepts it.
- **describe** and **explore** share an **EDA** Topic. Where the **Preparation** history
  is available, readers can compare the **Raw data** with the **Clean dataset** to see
  how preparation changed the population studied.
- **EDA** includes collinearity diagnostics. Recommendations to prune Predictors belong
  to feature engineering.
- **EDA** includes columns from a **Derived set** only when explicitly selected and
  identifies where each came from.
- A **Report** warns when an earlier run may have exposed Validation or Confirmation
  data used again. Findings influenced by that exposure need a qualification about
  their independence.
- A **Report** names the **Raw data** or **Clean dataset** it came from, and the
  **Decisions** behind it.
- A run writes one **Report** and many **Artifacts**.
- The **Topics** of a **Report** share one **Data packet**. Within a **Topic**, readers
  see shared findings once and can follow the findings for each **Target**.
- A **Topic** answers the same question across **Workflows**. Its findings reflect
  the evidence available to each run.
- A researcher can share selected **Topics** with the **Artifacts** they cite and
  all supporting evidence those Artifacts depend on.
- Each claim in a **Report** carries one or more **Citations**, each to an **Artifact**.
- **describe** needs no **Target**. An **explore** run analyses one or more **Targets**,
  each against the **Predictors** offered for it. A **Target** is offered as a **Predictor**
  of another only when named.
- Each method a **Report** uses has an entry in the **Statistics guide**, and links to it.
- A **Unit** is tracked at some **Nodes** of a **Causal graph** and not others. A **Node**
  whose dataset carries the **Unit key** measures the **Unit** there; a **Node** whose dataset
  doesn't, such as an upstream system, still affects it.
- A **Causal graph**'s edges run in time order. Where a dataset's times say otherwise, the
  **Report** warns.
- A **Clean dataset**, a **Causal graph**, and every set of columns a run writes for later
  runs carries its version in its name and is never changed: a change writes the next version.
  A **Run file** names the exact versions it reads.
- An effects run reads a list of **Causal graphs**, each named by its version, and compares
  them; it never merges them.

## Flagged ambiguities

- "glossary" meant two things: this file, the project's canonical words, and the
  **Statistics guide**. Resolved: two documents; "glossary" means this file.
- "clean" meant SQL-Composer's Clean branch and the data Preparation exports. Resolved: the
  branch is just `main`; "clean" belongs to the **Clean dataset**.
- "dashboard" meant both the interactive Report and the page that edits a Run file. Resolved:
  the **Report** shows a run's results; the **Dashboard** edits a **Run file**.
- "cluster" meant a **Segment** found by grouping rows that are alike, and the groups of rows
  whose errors move together in clustered standard errors. Resolved: say **Segment** for the
  first; "cluster" is kept only in the statistical sense, as in "errors clustered by day".
- "subgroup" meant a **Segment** and the rows a control chart plots as one point. Resolved: say
  **Segment** for the first; "subgroup" is kept only for a control chart's points.
- "primary" was given both to declared hypotheses and to any finding that answers the
  **Objective**. Resolved: only declared hypotheses, and the Confirmation part's checks of them,
  are primary.
- A chosen model's score on the Confirmation part read as primary, since the Confirmation part
  is where primary checks are made. Resolved: the run chose that model itself, so its score is
  **Checked on Confirmation**, an exploratory claim.
