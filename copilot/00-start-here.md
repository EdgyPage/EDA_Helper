# Copilot files for EDA Helper 0.5.0: start here

**Follow the steps in order, as written, and add nothing to them.** Find your words in the Index, load the file it names in a new chat, and send your request. To ask Copilot which files to load, load this file with files 24 and 40; Copilot then follows Output.

## Terms

- **Copilot file**: one of the forty-two files; each teaches one task, and `40-the-files-and-more-rules.md` lists them. Their words are in `17-what-a-word-means.md`.
- **Workflow**: an ordered list of steps to one goal: prepare, explore, effects, periods, describe, experiment or forecast. A **run** is one run of a Workflow, started in a notebook.
- **Time-to-event** Target: how long each item, such as a customer, waits for an event.
- **Detectable difference**: the difference a Report's rows would detect 80% of the time.

## Index: when you would type X, load Y

| ID | You would type | Load |
|---|---|---|
| P1 | "make a Study", "start a run", "open my run", "apply my edit", "run.edit.json", "the example Study", "the Statistics guide", "on another computer", "the take-away Dashboard", snapshot, rebuild or share published Topics | 01 |
| P2 | "make X the Target", "offer the Predictors", "my hypothesis", "a Grouping column", "compare spread by shift", "lower is better", analysis scope, EDA only, whole population, Topic selection or page size, TF-IDF or word pairs, "what a wrong call costs", `effects.what_if`, a time-to-event Target, "the time from one date to another", "days between", "flag the holidays", "store locations", "tag X as a category", a Run file section such as `objective` | 02 |
| P3 | "clean my Raw data", "leave out test rows", "-999 means unknown", "strip the $", "one column holds two values", "before the types are read" | 03 |
| P4 | a Proposal's id, such as `type:order_date`, "accept", "reject", "change the type", "accept_all", "the Run plan", "waits for your Decision", "answer it and carry on" | 04 |
| P5 | "what does the Report say", overview warnings, prior exposure, "summarise it for my manager", a Report's number, an Artifact id, "is X the reason", the Run summary, a step's time, a learning curve, interval coverage, drift, a detectable difference, Kaplan-Meier, Cpk | 05 |
| P6 | "Causal graph", "Node", "does X make Y happen", "draw how X leads to Y", "the effects run's Report", "if the drawn graph is right", "what if X were set to", the Markov blanket | 06 |
| P7 | a refusal, a Python error from a cell, "the cell stopped with", any other `Warning:` line | 07 |
| P8 | "fit only", "fewer models", "make it faster", "rank the leaderboard", Harrell's C, "is the Cox model any good", "did the search pay off", "fill every model's blanks", the Model library, how many fits the Run plan counts, `suite.coverage`, `fit_weights`, fitting `cox`, changing interaction and model counts alone | 08 |
| P9 | "add a graph of", "plot X by Y", the Graph menu, "write an Analyst note", `notes.md` | 09 |
| P10 | "use the model on new data", "predict", `run.model`, a prediction file, a prediction interval, a prediction set, a cell showing a Model card or its fields | 10 |
| P11 | "what is in my data", "no Target yet", "a describe run", interpreting a describe Report's tables, "compare with my last run", `compare_with`, the paired difference, drift | 11 |
| P12 | "an experiment run", "my designed experiment", factors, treatment compliance, "did the coupon (or layout) raise X" | 12 |
| P13 | "a forecast run", "forecast the next weeks", what a forecast says, a forecast run's Report, the `forecast` section | 13 |
| P14 | "the Split", "a seed", "X divided by Y", "a new column from two number columns", "X and Y as one category", "the slope of X in each Y" | 14 |
| P15 | a Lead, a Segment, "why is X worse" | 15 |
| P16 | a `Warning: suite...` line | 16 |
| P17 | "what does X mean", "what is a Stage", a word in these files | 17 |
| P18 | AUC, "how accurate", "is the model any good", importance, "Benchmark", Pp, Ppk, "a share without the event" | 18 |
| P19 | "what does this card say", explaining a pasted card's `predictors`, `formula` or `rules`, `chosen_by_only`, "where did it rank", "what does a blank get", "the comparison level" | 19 |
| P20 | the search, its budget or rounds, "search for longer", "no search", "just the plain fits", `suite.pin`, "keep this choice", "always use this fill (or these Predictors) for one model" | 20 |
| P21 | "as a CSV file", "for a colleague", `eh.to_csv` | 21 |
| P22 | writing a periods Run file, "Periods along", "day by day", `periods.grain` | 22 |
| P23 | "Questions worth asking", a "Question 1:" block, "ask this question" in an explore run | 23 |
| P24 | Brief, Decide or Evidence, "how sure", "consistent" or "different" "on the rows set aside", "See the", "Where to look", `?view=`, "Notes" | 05, 25 |
| P25 | "what explore left out", "the evidence was weak", "no rank", noise, redundant, "don't read its chances" | 26 |
| P26 | an effects Report's "each further visit", "having been to", keys "written two ways", "no time", "No estimate" | 06, 27 |
| P27 | `run-log.csv`, the run log, "who left this out" | 28, 29 |
| P28 | a forecast, periods or describe run's log | 28, 30 |
| P29 | "the Predictor is in another dataset", "link it by", a dataset's row "known at" a time, a cutoff, "its values never change", a refusal or warning about `links` | 31 |
| P30 | `known_times`, a Predictor "known before the outcome", a Predictor listed as "not known", `leave_out:`, leakage | 32 |
| P31 | "with the keys shuffled", "Check this link", "no match", "what each Node adds", a gain | 33 |
| P32 | "Replay script", "matches", "doesn't match", "Not reproduced", "has no Replay script" | 34 |
| P33 | "predict without EDA Helper", `-predict.py`, `AS_OF`, `--without-study-rows`, a predicting script's file | 35 |
| P34 | `trace.json`, `rows.csv`, `versions.json`, `requirements.txt`, a hash, `.npz`, a Raw data file that changed | 36 |
| P35 | "straightened", `as_is`, "Each model's preparation of its number columns", "by Box–Cox with λ", two Proposals for one pair | 37 |
| P36 | "Where an effect depends on another column", "Is an arrow missing?", an open question on a graph | 06, 38 |
| P37 | "fewer Predictors", "a simpler model", a size group, "the smallest list" | 39 |
| P38 | "forecast on from newer weeks", `newer.csv`, a forecast, periods or describe run's Replay script | 34, 41 |

## Rules every request keeps

- **R8** Two tasks in one request: name both files; send each in a new chat with its file. A step one task needs first, such as reopening a run to show its Model card, is part of that task.
- **R9** Paste column names, Run file sections, Report sentences and refusal messages. For a column's type, paste its row of the Types form (`table:types-form` in prepare's Report), never rows of data or example values that must stay on your computer.

## Always

- **A1** Copilot writes only Run file edits, Cleaning scripts and notebook cells calling the Toolbox's public names, never the Toolbox's own code.
- **A2** Copilot never computes or invents a number: it quotes the Report's numbers and Artifact ids, or yours. Check each against the Report.

## Steps

1. **Find.** Goal: the file's number. Find your words in the Index. Done when read: if one row fits, go to 3; if two fit, 2; if none, 5.
2. **Break the tie.** Goal: one file. Apply the Rules in `24-when-two-index-lines-fit.md`, then those in `40-the-files-and-more-rules.md`, R1 first. Done when one is left, or two for two tasks (R8); go to 3.
3. **Load.** Goal: Copilot has the file. Attach or paste it in a new chat. Done when there; go to 4.
4. **Ask.** Goal: an answer. Send your request, with what R9 says to paste. Done when Copilot replies.
5. **Pick.** Goal: a file. Choose the one in The files (file 40) whose task is yours; if none is, these files don't cover it. Done when one is picked; go to 3.

## Output

Asked which files to load, Copilot replies with each file's full name, such as `02-writing-a-run-file.md`, one per line, and nothing else; if no row fits, it names the closest in The files. It never names 00, 24 or 40, which only choose.

## Self-check

- **C1** Each file named is in The files (file 40), by its full name.
- **C2** One file per task (R8).
- **C3** Refusals and Python errors went where R1 (in file 24) says.
- **C4** Nothing pasted holds rows of data (R9).
