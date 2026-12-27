# The Replay script

Level: Green Belt
Kind: Idea
Runs as: an Idea
Source checked: yes

## What it is

A Python script that makes one model and its scores again without the Toolbox, or the numbers of a
run of another Workflow, as told below. It starts from the Raw data, runs your Cleaning
scripts on it where prepare did, and cleans it. Where the model reads columns from another
dataset, it does the same for that one and matches the rows of the two as the run did: only rows
known before the cutoff are read, and rows dated the cutoff's own day where either has no hour,
since the order can't be told. A row's cutoff is the time its outcome was recorded, or an earlier
one the Run file names. It makes the model's Predictors, fits the model, predicts, and scores the
parts of the Split the run scored it on: Validation, and for some models Confirmation too. It then
prints each score the Report gives beside the one it made. Read it to see how a score was made
from the Raw data once the run had chosen its model, or run it to check the score. It leaves out
how the run chose, as "What it can't tell you" says.

It is two files that belong together. The script is the one to read: it has each step in order,
with the reason for it. The file beside it, whose name ends in `_functions.py`, holds the
functions the script calls and the scores the run published. You can skip that one, but the
script can't run without it.

An effects run gets one script for each Target, `effects-` and the Target's name, and an experiment
gets one, `experiment.py`. These make estimates again instead of a model's scores: the row for each
Unit, or the experiment's rows, then each estimate the script lists where it opens. What it doesn't
make again is listed beside them. An effects script lists what each graph says to hold fixed for
each exposure, with the run log's reason for each column. A test of whether an effect depends on
another column names the columns it holds fixed. Those are its own estimate's, and the log gives no
reasons for them. The script doesn't choose either list, and an estimate is an effect only if the
graph is right.

A run of forecast, periods or describe gets one script, `forecast.py`, `periods.py` or
`describe.py`. It makes the numbers of the run log again and the Report's tables too, and writes
those tables to a folder beside itself, such as `describe-tables`.

- `forecast.py` makes each weekly series, the scores of the method kept, and the weeks ahead with
  their intervals. It also forecasts on from newer weeks: name a CSV file of the newer rows after the
  script, as the packet's `README.md` shows. It says how many weeks came in, warns of a week with
  no row, in the file or in one series, fits the same method to every week, and writes the weeks
  ahead to a file of its own. If the run ended midweek, it makes that week again from the Study's
  rows and the newer ones, and a row that is in both counts once. It leaves out a week whose rows
  don't make it whole, such as the file's newest one before it is over, and says so first. A week
  is whole if at least 1 in 10 of the run's own weeks also have no row on the days it lacks, as
  where a shop is closed on Sundays.
- `periods.py` is given where each Period along the timeline begins. It makes how clear the Periods
  are (how much nearer the weeks are to those of their own Period than to all weeks), the changes
  between them, the Periods that recur each year, the groups of days of the week, the tests of
  these two, and the Leads.
- `describe.py` makes the tables a section at a time: distributions, missing values, pairs, overlap,
  groups of rows, drift, weekly charts and capability.

## When the Toolbox runs or proposes it

The Toolbox writes it and never runs it. After any run but
prepare's and explore's, the script is in the Data packet's `replay` folder, and the Report names
it beside the numbers it makes. After an explore run, that folder holds the two files for each model that has a Model card, and for the baseline of
a time until an event, which has no card. Beside them is the recipe, the list of steps they were
built from. The packet's `README.md` says how to run the script. Where a model has no script, the
Report says why, such as when it needs a column of a Derived set that wasn't read from another
dataset by a link, since that column was made after prepare. The packet's `README.md` lists those
models too. Data prepared before version 0.6 needs prepare run again, then explore, before it gets
one.

## What it assumes, and how the Toolbox checks

The script compares each Raw data file's hash with the run's. A hash is a fingerprint that changes
if one byte does. It also compares the versions of Python and of each package it imports: numpy,
pandas and those its model needs of SciPy, scikit-learn and statsmodels. A difference is a
warning, and the script carries on. It runs the Data packet's copy of each Cleaning script, and
warns where that isn't the one prepare ran. It hands the script the same chunks of rows as prepare
did. Write a Cleaning script to work on each row by itself all the same: one that reads its whole
chunk, such as for a mean, gives values that change with how the file is cut.

If a Raw data file or a Cleaning script isn't found, a Raw data file can't be read or lacks a
column the model needs, or a Cleaning script stops with an error, it warns, names what is wrong,
and makes the model again from the Clean dataset prepared from that file. It then says that the
steps before it weren't checked. Each dataset it reads goes back to its own Clean dataset, and
the others are still made again. It ends early where that Clean dataset can't be read either, or
where the packet has no `rows.csv`. It then shows the published scores and says what is
missing. If its functions file isn't beside it, Python stops at once and names it.

## Its effect size, and how to read it

Read the last line, the verdict. For example, a Report gives a median miss of 11.94 dollars,
which the script's table calls `median_error`:

- "matches": the script made 11.94 again, and every other score, within 1 part in 1,000,000, from
  the same data and versions.
- "matches, but not everything could be checked or is as it was in the run", then which, such as
  another version of numpy, or a run that doesn't say which Raw data rows it read: the scores still
  agree.
- "doesn't match": at least one score differs by more. The line names one, and the table above it
  shows how far off each is. If a Raw data file has changed too, the line says so, but the script
  can't say which difference moved the score.
- "Not reproduced", then what is missing: the script couldn't go on, so it made no score again. This
  says nothing against the Report's scores. If you moved the script, run it again with
  the Study's folder after its name.

In the functions file, the function that works a score out says what it is: `number_scores_of`,
`follow_up_scores_of` for the time until an event, or for classes `class_scores_of` and
`every_class_scores_of`. A model of the time until an event is never scored on the Confirmation
part, so its script checks the Validation score alone and says so.

For every Workflow but explore, each number goes by its name in the run log, such as `estimate`,
`low` and `high`, or `p_value`. The Data packet's `run-log-actions.csv` says what each name means.
For forecast, periods and describe, "matches" is said of the tables too. Where a table differs, the
line names its file and column. Where you gave `forecast.py` newer weeks, the line goes on to say
whether they were used, and if not, why.

## What it can't tell you

Whether the model is a good one, or the data are right. The script takes as given what the run
chose (the Split, how to read each column, the list of Predictors, a tree rule's thresholds and
levels, and every setting), and works out again the cleaned values, the Predictors made from
them, the fit, the predictions and the scores. So a match means that the Report's scores follow
from the data and those choices, not that the choices were good ones. It leaves out the
prediction interval and the search that chose among models.

A script of effects can't say whether the graph is right. It leaves out how the graph was checked
against the data, the graph search, the Bayesian network with its what-if answers, and the Markov
blankets. A forecast from newer weeks doesn't choose the method again, so make a new run once much
has come in. A script of periods doesn't search the timeline again, so it leaves out that test's
p-value. One of describe leaves out the unusual rows, the adjusted graph, adversarial validation and
the top terms. A script of an experiment prints the ANOVA table's sums of squares and F beside the
published ones and doesn't compare them. Each script names what it leaves out where it opens.

## Sources

- Sandve, G. K. et al. (2013), "Ten Simple Rules for Reproducible Computational Research", PLOS
  Computational Biology, journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1003285:
  keep how each result was made, the exact versions used and the random seeds.
