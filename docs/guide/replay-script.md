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

A second script, the predicting script, uses the same model on new rows. It is in the packet's
`predict` folder, under the model's number with `-predict.py` at the end, and has a functions file
too. A Replay script fits the model again to check it. A predicting script never fits: it opens
the model's saved weights, the numbers it predicts from, and reads a new file as the run read its
own. The file it writes has your rows as they were, then the prediction with its interval and
that interval's level, or the chance of each class. Two columns end it: `outside_training`, yes or
no, and `check_this_row`, which says what to know about the row.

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

Where the Toolbox can't write a script, only that script is missing, such as when the run log lacks a
value it needs. Every number in the Report stands. The packet's `README.md` lists every missing script
with the reason, and what helps. What `run.go()` prints names up to three models for a reason, and up
to three reasons, then points to that file. The leaderboard marks each model that lacks a script for
any reason, such as weights the run didn't save, and the mark links to the reason. You can't check a model's
numbers by running a script where it has no Replay script.

To build a model's scripts again, such as after you changed or deleted one, call
`run.build_scripts("7")`, with the number its Model card gives, or the card's identifier, such as
`late-logit-full`. After an explore run, a script is named by its model's number, such as
`model-7.py`, and opens with the model's full name. For a run
of any other Workflow, give the script's name without `.py`. It builds them from the recipes
in the packet, and needs neither the Study's data nor the model's saved weights. It writes over a script you
edited, so copy that one to another name first.

A model has a predicting script where the run saved its weights. The packet's `README.md` says how
to run one, and why any other model has none. The Toolbox writes these too and never runs them.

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

A predicting script warns and carries on too, which can end with no row predicted: it prints how
many were. It counts each of these on the screen, and says it in the last column,
`check_this_row`, of each row it is true of, the most serious first:

- a missing value, or a column that isn't in the new file, which it reads as missing on every row.
  Where the run filled that column's gaps, it fills them with the value the run used, such as
  the Training median;
- a level that no Training row held. Where the run pooled its rare levels into one, the script
  reads a new level as that one;
- a number outside the range of the Training rows. `outside_training` is then yes, as it is for a
  new level, and `check_this_row` names each such column and how far the furthest is outside. The
  script looks at one column at a time, so it misses an unusual mix of values that are each
  ordinary;
- where the model reads another dataset, nothing there for the new row. `outside_training` is then
  yes too, since nothing the model learned speaks of such a row. `check_this_row` says why, and
  names each value that was filled, up to five by name.

Where every row gets the same prediction, the first line of its summary says so. If no row matched
another dataset, that line shows how each of the two writes the key that matches them, such as
`A-17` in one and `A17` in the other.

New rows are nearly always later than Training's, so a date isn't marked for that. The screen says
once how many rows are later than Training's last date, and by how many days. What the model reads
of a date, such as its week, is checked as any number is.

A row that still lacks something the model needs, or has a level it has no way to read, has no
prediction, and `check_this_row` says why. Where a Predictor comes from a Unit's earlier rows, or
compares a row with its group, the script reads the Study's own rows: from the Raw data, or from
the Clean dataset where that isn't found. With neither, it counts those values as missing. A Unit
with no earlier row in the days a Predictor looks back over can leave its row with no prediction
too.

Where the model reads other datasets, such as a customer's visits, the script joins them to the
new rows as the run did. A new row reads the visits with the same keys, such as the customer's
number, known before its cutoff. Most new rows have no outcome yet, so the time it is recorded, such
as when an order shipped, isn't there. Leave it empty: the row then reads the visits known before
its earlier cutoff, if the Run file names one and the row has it, and otherwise every visit known by
now. The screen says how many rows had no such time and what they read. To predict as things stood
at an earlier time, write that time after `AS_OF` at the script's top. The script's opening and the
packet's `README.md` say which columns and times each file needs.

A visit with no time is never read. A visit dated the cutoff's own day counts too, where the visit
or the cutoff has no hour, and the screen says for how many new rows the last one read was such.

The script's top names a file for the newer rows of each dataset. With no such file, it reads the
rows the Study holds, and says so. With one, it reads both. A row of your file that is the same as
one of the Study's in every column the model reads is taken as that row, and counts once, even where
the two differ in another column. The screen says how many did. With `--without-study-rows` it reads
your file without the Study's rows of that dataset, and still reads the Study for a dataset you give
no file for. A dataset whose values never change is different: a row of your file takes the place of
the Study's of the same key.

The script's opening says whether it needs the Study's data. It stops, and predicts nothing, where
the command names a dataset or a file it can't find, so that it never leaves out a file you meant
to give. It also stops where it can't read a file you give or the weights, or where the file of new
rows has none of the columns the model needs.

## Its effect size, and how to read it

Read the last line a Replay script prints, the verdict. For example, a Report gives a median miss
of 11.94 dollars, which the script's table calls `median_error`:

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

Whether a predicting script's interval holds for a row unlike Training's. The run made the
interval wide enough to hold a share of the Validation rows' actual values, such as 90%, and only
checked it on rows like Training's. For a distance of 900 km where Training's furthest was 85, it
is no wider than for any other row, so don't trust it where `outside_training` is yes. It was
measured on rows that had their values from the other datasets too, so it may be too narrow for a
row whose values were filled. On ordinary
new rows too, values can fall outside more often than the Validation rows' did.

Whether the model is a good one, or the data are right. A Replay script takes as given what the run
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
