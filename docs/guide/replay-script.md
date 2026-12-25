# The Replay script

Level: Green Belt
Kind: Idea
Runs as: an Idea
Source checked: yes

## What it is

One Python file that makes one model and its scores again without the Toolbox. It starts from the
Raw data, cleans it, makes the model's Predictors, fits the model, predicts, and scores the
Validation and Confirmation parts. It then prints each score the Report gives beside the one it
made. Read it to see every step behind a number, or run it to check the number.

## When the Toolbox runs or proposes it

The Toolbox writes it and never runs it. After an explore run, the Data packet's `replay` folder
holds the script and its recipe, the list of steps it was built from. The packet's `README.md`
says how to run it. So far only a shallow tree can have one, for a Target that is a number. The
Report says why where a shallow tree has none, such as when it reads a kind of Predictor the script
can't make yet. Data prepared before version 0.6 needs prepare run again, then explore, before it
gets one.

## What it assumes, and how the Toolbox checks

The script compares each Raw data file's hash with the run's. A hash is a fingerprint that
changes if one byte does. It also compares the versions of Python and of each package it
imports: numpy, pandas and scikit-learn. A difference is a warning, and the script carries on. If
a Raw data file isn't found, it starts from the Study's Clean dataset and says that the steps
before it weren't checked. It ends early only where it has nothing to work from, such as when
neither is in the folder it looked in, or the packet has no `rows.csv`. It then shows the
published scores and names what is missing.

## Its effect size, and how to read it

Read the last line, the verdict. For example, a Report gives a median miss of 11.94 dollars,
which the script's table calls `median_error`:

- "matches": the script made 11.94 again, and every other score, within 1 part in 1,000,000, from
  the same data and versions.
- "matches, but not everything is as it was in the run", then what differs, such as another
  version of numpy: the scores still agree.
- "doesn't match": at least one score differs by more. The line names one, and the table above it
  shows how far off each is. If a Raw data file has changed too, the line says so, but the script
  can't say which difference moved the score.
- "Not reproduced", then what is missing: the script had nothing to work from, so it made no score
  again. This says nothing against the Report's scores. If you moved the script, run it again with
  the Study's folder after its name.

In the script, the function `number_scores_of` says what each score is.

## What it can't tell you

Whether the model is a good one, or the data are right. The script takes as given what the run
chose (the Split, how to read each column, the list of Predictors and every setting), and works
out again the cleaned values, the Predictors made from them, the fit, the predictions and the
scores. So a match means that the Report's scores follow from the data and those choices, not that
the choices were good ones. It leaves out the prediction interval and the search that chose among
models.

## Sources

- Sandve, G. K. et al. (2013), "Ten Simple Rules for Reproducible Computational Research", PLOS
  Computational Biology, journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1003285:
  keep how each result was made, the exact versions used and the random seeds.
