# Copilot file 17: What a word means (EDA Helper 0.5.0)

**Follow the steps below in order, as written, and add nothing to them.** Explain only the words asked about, in the words of Terms.

Objective: say what a word these files, a Report or a refusal uses means. Load this file alone, in a new chat.

## Terms

- **Toolbox**: EDA Helper, the folder of Python `eda_helper/`, which reads a table of data, runs the routine analysis on it and writes a Report.
- **Copilot file**: one of the files in this folder; each teaches Copilot one task. File `00-start-here.md` says which to load.
- **Study**: the folder for one business problem, holding your data and every run.
- **Workflow**: an ordered list of steps to one end goal: prepare, explore, effects, periods, describe, experiment or forecast. A **run** is one run of a Workflow, started in a notebook.
- **Raw data**: your data as it left the database, every value a string, in CSV files or zips of them.
- **Run file**: `run.json` in a run's folder, which says what the run reads and does: its **Targets** (columns it explains), the **Predictors** offered for each, its **Grouping columns** (each value analysed apart) and how its **Split** divides the rows.
- **Time-to-event** Target: how long each thing followed, such as a customer, waits for an event, such as days until an order ships.
- **Dashboard**: a page, opened in a browser, that edits a Run file and draws a Causal graph.
- **Take-away Dashboard**: a run's own Dashboard, one page in its folder holding its Run file, to edit the run on a computer whose browser runs scripts.
- **Cleaning script**: a short Python file you write to fix your Raw data before prepare reads its types.
- **Proposal**: a change the Toolbox offers, with its evidence; your **Decision** answers it.
- **Report**: a run's overview and linked pages; each claim cites an **Artifact**, a file with an id such as `table:types-form`.
- **Run summary**: the part of a Report saying how long each step took, the memory it used and a rough count of its operations.
- **Segment**: a group of rows analysed on its own. **Lead**: a place, such as a Segment, worth looking into in person; never a finding.
- **Period**: a span of time whose Predictors differ from those beside it.
- **Analyst note**: text you write beside a part of a Report, shown as yours and never cited as evidence.
- **Reader note**: what a reader writes on a page of a Report with its Notes button, kept in their browser and the file they save, never in the Report.
- **Detectable difference**: the difference a Report's rows would have detected 80% of the time; a smaller one may be there unseen.
- **Causal graph**: a drawing of which business quantities you believe affect which, each a **Node**; an effects run reads it. A **visit** is one of a Unit's events at a Node, such as one inspection of an order. A **Bayesian network** models a Node's values given its parent Nodes. A **Markov blanket**: columns that, once known, leave the rest nothing to add on the Target.
- **Refusal**: the Toolbox's message, `Refused: ...` on the last line of a stopped cell. A **Warning**, a line `Warning: ...` in a cell's output (not a Proposal's warning), stops nothing: the run goes on as written.
- **Model library**: every model the Toolbox can fit, with the Target types each takes, when it runs and its time and memory cost; a Run file chooses from it.
- **Guided search**: an explore run comparing ways to prepare and fit, one **Stage** (one choice) at a time, its options scored by a **Stand-in model**. Its **Search plan** lists each Stage's fits; its **Budget** is the minutes it plans for.
- **Target gate**: the check made on a Target before its Guided search. Where two simple models show no clear evidence of predicting it, the Report warns that the evidence was weak, and the search runs anyway.
- **Link**: how a run matches the rows of another dataset to the Target's, by the key columns they share. Only rows **known at** a time before the row's **cutoff** are read: its outcome's time, or an earlier one the Run file names.
- **Run log**: `run-log.csv`, a row for each decision a run logs, with who took it and why.
- **Replay script**: a Python file a run writes that makes a model's scores, or a run's estimates, again without the Toolbox. A **predicting script** predicts new rows without it. The Toolbox writes both and runs neither.
- **Weights**: the numbers a fitted model predicts from, in two files beside the saved model.
- **Preparation**: how a model in the Guided search reads its number columns. `as_is` is as they are, which a model that scales its columns then scales by their mean and spread. `straightened` puts each skewed column through a power first, such as a log, which draws in its long tail. Seven models choose between them, each by its own score: OLS, Logit, the median regression, elastic net, the linear SVM, the linear SVR and kNN. A tree has no such choice: a single or boosted tree splits a column at the same rows either way, and a forest at almost the same.
- **Predictor screen**: a quick reading of the rows models are fitted on, which keeps the Predictors with enough evidence before any model is fitted. Each screen gives the search one list of Predictors to try. An example for the list `"relief"`: pressure, where parts alike in all else pass at one pressure and fail at another.
- **Predictor record**: what a run found of every Predictor offered for a Target, whether or not the chosen model reads it. One left out is classed as noise, redundant, interaction-only or uncertain.
- **Family**: a kind of model, such as linear models, forests or boosted trees. Its models share one list of Predictors in the search.
- **Plain fit**: a fit with the run's own settings; a **Variant** changes one choice. The **Leaderboard** ranks a Target's fits.
- **Rote feature**: a Predictor made from a column by its type, such as a date's month. An **Interaction feature** combines two Predictors.
- **Model card**: the written record of one fitted model, so it can be rebuilt and used on new data after the run.
- **Prediction interval**: a range around a number prediction meant to hold, say, 90 of 100 outcomes; a **Prediction set** lists classes for a class Target.
- **Graph request**: one graph a person asks a run's Report to draw, in its Run file's `graphs`, of a kind from file 09's Graph menu. A **Model curve**: a model's prediction as one Predictor moves.
- **Unusual rows**: rows whose values rarely occur together. **Drift**: Predictor values changing between parts of the Split or over time.

## Patterns: when the person says X, do Y

| ID | The person says | Do |
|---|---|---|
| P1 | "what does X mean", "what is a X" | W1, R1 |
| P2 | a word not in Terms | R3 |
| P3 | "and how do I...", a task with the word | R4 |

## Rules

- **R1** Give the word's entry in Terms, in its words, then one sentence on where the person meets it (a Report, a Run file, a notebook cell).
- **R2** Quote the pasted sentence's numbers and Artifact ids as written, if it holds any; never compute one.
- **R3** A word not in Terms: say these files don't define it, and if the person pasted a Report sentence holding it, quote that sentence; never make up a meaning.
- **R4** A task, such as writing a Run file: say to find its words in the start-here file's Index and load the file it names; the task is that file's, not this one's.

## Worked patterns

### W1: a word in a Report

Person: "My Report says the search froze a Stage. What is a Stage?"

Reply: A Stage is one choice the Guided search makes at a time, such as how to fill blanks, its options scored by a Stand-in model. You meet it in an explore run's Report, under "The search's path". To change the search, find "search for longer" in the start-here file's Index.

## Steps

1. **Read** the words asked about. Done when you have each; go to 2.
2. **Find** each word's Patterns row. Done when each has one; go to 3.
3. **Write** each by its row. Done when each is answered; go to 4.
4. **Check** each Self-check line; fix any that fails. Done when all hold; go to 5.
5. **Reply** as Output says. Done when sent.

## Output

1. **Meaning**: one to three sentences per word, from Terms.
2. **Where next**: for a task with the word, one sentence pointing to the start-here file's Index (R4).

## Self-check

- **C1** Each meaning is its entry in Terms, nothing added.
- **C2** Each number and Artifact id is in the pasted text, written as there.
- **C3** No word was given a meaning Terms lacks.
