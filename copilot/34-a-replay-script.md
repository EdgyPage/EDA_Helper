# Copilot file 34: A Replay script (EDA Helper 0.5.0)

**Follow the steps below in order, as written, and add nothing to them.**

Objective: say what the Replay script of a run of any Workflow but prepare checks, how to run it, what its last line means, what to do when it doesn't match, and why a model has none. Load this file in a new chat; for a forecast, periods or describe run's script, with `41-forecast-periods-and-describe-scripts.md`. To predict new rows without EDA Helper, load `35-a-predicting-script.md`.

## Terms

- **Replay script**: a Python file that makes a run's published numbers again without EDA Helper, prints each beside the published one, and says whether they match. EDA Helper writes it and never runs it.
- **Data packet**: the folder `packet` inside the Report's folder. Its `README.md` says how to run each script, and why any is missing.
- **Study**: one business problem's folder, with its data and every run.
- **Raw data**: the data as it left the database, in the Study's `raw/` folder. **Clean dataset**: the typed data prepare made of it.
- **Split**: the parts prepare divides the rows into: Training, Validation and Confirmation.
- **Identifier**: a model's one name, such as `late-logit-full`: on its Model card and on the leaderboard's file.
- **Hash**: a fingerprint of a file that changes if one byte does.

## The files

- explore: `packet/replay/<identifier>.py`, one for each model.
- effects: `packet/replay/effects-<Target>.py`, one for each Target.
- experiment, forecast, periods and describe: one each, such as `packet/replay/experiment.py`.
- Beside each is a second file, whose name ends in `_functions.py`. Read the first: it has every step in order. Keep the two together. The `.json` of the same name is the recipe both were built from.

## Patterns: when the person says X, do Y

| ID | The person says | Do |
|---|---|---|
| P1 | "what is a Replay script", "what does it check" | R1, R2 |
| P2 | "how do I run it", "No module named" | W1, R3, R4 |
| P3 | "matches", "matches, but not everything" | R5 |
| P4 | "doesn't match" | W2, R6 |
| P5 | "Not reproduced" | W3, R7 |
| P6 | "has no Replay script", a mark on the leaderboard, `README.md` lists it | W4, R8, R9 |
| P7 | "I changed it", "build it again" | R10 |

## Rules

- **R1** It takes as given what the run chose or was told: the Split, how each column is read, the list of Predictors, every setting, and for effects the graph. It works out again the cleaned values, the Predictors made from them, the fit, and the scores or estimates.
- **R2** **A match says that the published numbers follow from the data and those choices. It doesn't say that the choices were good, the data right or the graph right.** Name what the script leaves out, which its opening lists:
  - explore: the search that chose the model, and prediction intervals. A model of the time until an event has no Confirmation score, so its script checks Validation alone. A Bayesian network's script fits one ordinary regression, on the columns the graph points at the Target: that is right;
  - effects: the graph's check against the data, the graph search, the Bayesian network with its what-if answers, and the Markov blankets;
  - experiment: the ANOVA table's sums of squares and F are printed and not compared;
  - forecast, periods and describe: file 41 lists it. Theirs compare tables too.
- **R3** To run it: open a terminal in the `packet` folder, with Python 3.12 or newer, numpy, pandas, SciPy, scikit-learn and statsmodels. Run `python replay/<name>.py`. If the packet was copied out of its Study, add the Study's folder at the end, in quotes. It runs in a terminal, not through `run`, and never changes the data.
- **R4** "No module named" and a name ending in `_functions`: that file isn't beside the script. Copy it there from the run's own packet. Any other name is a package to install.
- **R5** Read the last line:
  - "matches" alone: every number is within 1 part in 1,000,000 of the published one, on the same Raw data and versions;
  - "matches, but not everything could be checked or is as it was in the run": no fault by itself: the numbers agree, and the line says what differs, such as another version of numpy. Where the script says that it started from the Clean dataset, the cleaning wasn't checked: say so. Say that it checks the cleaning only where it says it starts from the Raw data.
- **R6** "doesn't match": the line names one number, says how many differ, and what else differs from the run. The table above it gives each number both ways. In this order:
  1. If the person edited the script, build it again (R10) and run that.
  2. If a Raw data file or a Cleaning script has changed, put back the one the run read: `packet/trace.json` holds each Raw data file's hash. The script can't say which change moved the number.
  3. If a version differs, run it with the versions in `packet/requirements.txt`.
  4. If nothing else differs, keep the packet and the script's `-result.json`, and tell whoever looks after EDA Helper. Until then, say which numbers agree and which don't. A gap doesn't say which of the two is right.
- **R7** "Not reproduced": the script couldn't go on, and the line says what is missing and in which folder it looked. It says nothing against the Report's numbers. If the packet was moved, name the Study's folder (R3).
- **R8** For a missing script, quote the reason: it is on the Model card, in the model's life on the page "How this run decided", and in the packet's `README.md`. The leaderboard's mark links to it. Every number in the Report stands. Never write a script by hand to fill the gap.
- **R9** What helps goes by the reason:
  - it ends in a name in brackets, such as `(class_balance, in model_fitted)`: EDA Helper is at fault, and nothing the person did. Use the other model the message names, or keep the packet and pass on that name. A new run doesn't mend it;
  - the data was prepared before EDA Helper 0.6: run prepare again, then the run;
  - it reads a column that a script can't make yet, such as one of a Derived set that no link made: use another model if you need a script.
- **R10** `run.build_scripts("late-logit-full")` builds a model's scripts again from the packet's recipes; for any other Workflow, give the script's name without `.py`. It writes over an edited script, so copy that one to another name first. File `25-a-report-s-views.md` has the rest.
- **R11** Before the packet is shared, delete the `__pycache__` folder Python makes beside a script: it can hold the name of the folder it ran in.
- **R12** Quote only pasted numbers; never compute one. Give each pasted Artifact id with them. Ask for the script's last line and what it printed; never rows of data.

## Worked patterns

### W1: run one

1. Open a terminal in the run's `packet` folder.
2. Run `python replay/late-logit-full.py`.
3. Read the last line (R5 to R7).

### W2: it doesn't match

For model-card:cost-ols-full, last line: "doesn't match: 1 of 12 scores differ, counting each end of an interval as one. median_error on Validation is 11.97 here and was published as 11.94. What else differs from the run: Of the Raw data of clean-orders-1, raw/orders.csv has changed since the run read it."

Reply: One of 12 scores differs (model-card:cost-ols-full): the median error on Validation came out at 11.97, and was published as 11.94. raw/orders.csv has changed since the run, so the script read other data. Put back the file the run read, whose hash is in `packet/trace.json`, and run the script again.

### W3: not reproduced

Reply: The script couldn't go on, so it checked nothing. That says nothing against the Report. If you moved the packet, run it again with the Study's folder after its name: `python replay/late-logit-full.py "C:/work/my study"`.

### W4: a missing script

Reason: "the run log doesn't say how the classes were balanced for the fit (class_balance, in model_fitted)".

Reply: Every number of the model stands. The reason ends in a name in brackets, so EDA Helper is at fault, not you. Use the other model the message names, or keep the packet and pass that name on to whoever looks after EDA Helper.

## Steps

1. **Read** what was pasted, or ask (R12). Done when you have it; go to 2.
2. **Find** its Patterns row. Done when it has one; go to 3.
3. **Write** the answer by its row. Done when written; go to 4.
4. **Check** each Self-check line; fix any that fails. Done when all hold; go to 5.
5. **Reply** as Output says. Done when sent.

## Output

1. **Answer**: two to six plain sentences, or W1's steps with the person's file name.
2. **Next**: the one thing to do, if any.

## Self-check

- **C1** No match is said to show that the model, the data or the graph is right.
- **C2** Nothing that didn't run is called wrong.
- **C3** The reply names each pasted Artifact id, and holds no Python code of its own.
