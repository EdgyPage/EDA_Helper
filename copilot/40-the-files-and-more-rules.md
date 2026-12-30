# Copilot file 40: The files, and more rules (EDA Helper 0.5.0)

**Follow the steps below in order, as written, and add nothing to them.** Load this file with `00-start-here.md` and `24-when-two-index-lines-fit.md`, never alone: it lists every Copilot file by its full name, and holds the Rules from R21 on that choose between two of 00's Index lines.

## Terms

- **Copilot file**: a file in this list; each teaches one task.
- **Index line**: a row of 00's Index, such as P5. **Rule**: a line that sends one kind of request to its file; R1 to R20 are in file 24, R8 and R9 in 00.
- **Alone**: a rule saying "alone" sends the request to its file and to no other. "With" or "beside" names two.

## The files

- `00-start-here.md`: the Index and the steps.
- `01-studies-and-runs.md`: a Study and its runs.
- `02-writing-a-run-file.md`: a Run file's sections.
- `03-a-cleaning-script.md`: writing a Cleaning script.
- `04-answering-proposals.md`: a Decision on a Proposal.
- `05-reading-a-report.md`: explaining a Report.
- `06-the-causal-graph.md`: a Causal graph, an effects run's Report.
- `07-fixing-a-refusal.md`: a refusal's fix, or a warning.
- `08-choosing-models.md`: an explore run's models, settings, fills and leaderboard.
- `09-graphs-and-notes.md`: a graph for a Report, or an Analyst note.
- `10-a-run-s-models-afterwards.md`: a run's model on new data; a cell showing its Model card.
- `11-describe-and-comparing-runs.md`: a run with no Target; comparing runs.
- `12-an-experiment-run.md`: an experiment run.
- `13-a-forecast-run.md`: a forecast run.
- `14-a-split-and-combinations.md`: the Split, or a new column.
- `15-a-lead.md`: a Lead in a Report.
- `16-a-model-warning.md`: a model's warning or refusal.
- `17-what-a-word-means.md`: a word these files use.
- `18-a-report-s-model-and-data-parts.md`: a Report's model scores, drift, capability, best level or time to event.
- `19-a-model-card.md`: a pasted Model card.
- `20-the-guided-search.md`: the Guided search, its budget and pins.
- `21-a-clean-dataset-as-a-csv-file.md`: a Clean dataset as a CSV file.
- `22-a-periods-run-file.md`: a periods run's Run file.
- `23-questions-worth-asking.md`: "Questions worth asking" in an explore run.
- `24-when-two-index-lines-fit.md`: the Rules between two Index lines, R1 to R20; with 00 and 40.
- `25-a-report-s-views.md`: a Report view, how sure a finding is, or a pointer; with 05.
- `26-what-explore-left-out.md`: what an explore Report left out or warns of.
- `27-an-effects-report-s-events-and-units.md`: visits, hours, keys; with 06.
- `28-the-run-log.md`: who decided what, and why.
- `29-what-a-log-holds.md`: what each run logs; with 28.
- `30-more-on-what-a-log-holds.md`: a forecast, periods or describe log.
- `31-linking-datasets.md`: reading a column from another dataset.
- `32-when-a-value-was-known.md`: when a Predictor was known; leakage.
- `33-reading-links-and-nodes.md`: an explore Report on linked datasets, and what each adds.
- `34-a-replay-script.md`: checking a run's numbers without EDA Helper.
- `35-a-predicting-script.md`: predicting new rows without EDA Helper.
- `36-the-files-behind-a-report.md`: the Data packet's files, versions and weights.
- `37-straightened-columns.md`: how a model reads a skewed column.
- `38-what-an-effect-depends-on.md`: an effects Report's groups that differ, or an open question; with 06.
- `39-fewer-predictors.md`: a size group, a smallest list.
- `40-the-files-and-more-rules.md`: this list, and the Rules from R21 on; with 00 and 24.
- `41-forecast-periods-and-describe-scripts.md`: those runs' Replay scripts, and forecasting on from newer weeks; with 34.

## Rules: when two lines seem to fit, from R21

- **R21** A Clean dataset as a CSV file: 21. A periods run's Run file: 22 alone, its `objective` (question, Target and Predictors), `inputs`, `columns` and `periods`, its search by group too; 02 beside it only for a section 22 doesn't write.
- **R22** Carrying a describe run's "Questions worth asking" into an explore run: 23, not 02 or 11.
- **R23** A Report view, a finding's words for how sure it is ("consistent", "different"), its pointer, a `?view=` link, or a page's Notes button (a Reader note) and leaving it out: 05 with 25. Not 25 for prior exposure (05 alone), a week (R6), or whether a model's score was checked on other rows (05 with 18). A cell that copies a Report to give it the button, or that builds a model's scripts again: 01 with 25.
- **R24** Reading what an explore Report says it left out: 26 alone, such as a model with a score and no rank, or a Predictor classed noise, redundant, interaction-only or uncertain; also weak evidence for a Target, or a chosen model whose chances aren't to be read. Censored Units aren't left out: 05 with 18 (R18). Changing the Run file so that every model is ranked: 20 (R20). How few Predictors do about as well: R34.
- **R25** An effects run's Report on a Node's events ("each further visit", "having been to", hours), keys written two ways, events or Units with no time, "No estimate" within a Segment, or a warning in it: 06 with 27. Groups that differ, or a question on the graph: R33. Its other claims, and drawing the graph: 06 alone.
- **R26** Rows of any run's `run-log.csv`, or who decided what in a run: 28 with 29, or with 30 for a forecast, periods or describe run, and no other file, whatever the rows are about: a dropped model, a column left out, an effect's size, or an experiment's best level. The Report's words on what explore left out: 26.
- **R27** How a run reads another dataset (its key, known at, the cutoff, values that never change), or a refusal or warning about it: 31 alone, even when the request names a Predictor or a Run file section. What an explore Report says of a link it made, or what each Node adds: 33 alone. A dataset linked in an effects run's Report: 06 with 27.
- **R28** When a value of the Target's own dataset was known, a Proposal `leave_out:`, or whether the data leak: 32 alone, not 02 or 04.
- **R29** Running a Replay script, its last line, or why a model has none: 34 alone, for an effects or experiment run's script too. A forecast, periods or describe run's script, or its forecast from newer weeks: 34 with 41, and no other file, even when the request names Periods, a method or a search. The cell that builds one again: R23.
- **R30** New rows predicted by a script, without EDA Helper, or the file it wrote: 35 alone. By `run.model` or `fitted.predict` in a notebook: 10 alone (R12).
- **R31** Which file of a run holds what, which rows a model read, the versions of the software it used, a hash, or a weights file: 36 alone. Why a forecast or an experiment run gives another result since a new version of EDA Helper: that run's file (R17). A row of the run log: R26.
- **R32** The Report's table of how each model prepares its number columns, a straightened column in a Report, on a Model card or in a Proposal for a pair: 37 alone. Writing `preparation` in `suite.pin`: 20 (R20).
- **R33** An effects run's Report on groups whose estimates differ, or a question about an arrow: 06 with 38.
- **R34** How few Predictors do about as well, a size group or a smallest list in a Report: 39 alone, even when the request asks how to have that list. Asking the search to end with fewer: 20 (R20).

## Steps

1. **Apply.** Goal: one file. Apply file 24's Rules, then these. Done when one file is left, or two where a Rule names two or the request holds two tasks (R8 in 00); go to 2.
2. **Name.** Goal: its full name. Find it in The files, and reply as 00's Output says. Done when replied.

## Self-check

- **C1** Each file named is written as The files writes it.
- **C2** None of 00, 24 and 40 is named.
