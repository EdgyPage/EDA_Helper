# Copilot file 24: When two Index lines fit (EDA Helper 0.5.0)

**Follow the steps below in order, as written, and add nothing to them.** Load this file
with `00-start-here.md`, never alone: when two of 00's Index lines fit a request, these Rules
choose the file to load.

## Terms

- **Index line**: a row of 00's Index, such as P5, naming the words a person would type and
  the file to load for them.
- **Rule**: one line below, R1 to R26, sending one kind of request to its file, or to two
  files when it says "with" or "beside". R8 (two tasks in one request) and R9 (what to
  paste) are in 00, since every request keeps them.
- **Alone**: a rule saying "alone" sends the request to its file and to no other.

## Rules: when two lines seem to fit

- **R1** A refusal or a Python error pasted from a cell: 07 alone, even one naming a run or
  `open_run`, and every "`run.json` isn't a valid Run file" refusal, whatever key it lists;
  except one about a graph the person asked for, such as a scatter, even one naming only a column
  (09 alone); a warning in an effects run's Report (R25); one naming a describe run or
  `compare_with` (11); any other refusal or warning about `suite` or `columns.fills` (16); or one
  of an experiment or forecast run (R17).
- **R2** A change to Raw data before its types are read, or one no Proposal offers (rows to leave
  out): 03. Answering a Proposal the run printed: 04. Setting a column's kind in the Run file,
  such as "tag X as a category" (`columns.kinds`): 02, not 04.
- **R3** Writing a Cleaning script's code: 03. Only naming it in a Run file's `cleaning_scripts`:
  02.
- **R4** A new column by arithmetic on number columns (a ratio, difference, sum or product), or
  changing the Split: 14. Comparing spread by group, direction and smallest worthwhile change
  belong to 02 alone. Every feature the Run file asks for by name is 02, not 14: the days between
  two dates, a holiday flag from a CSV of dates, a location from lat and lon, counts within a
  distance, location clusters, text terms or word pairs. The time from one date to another as a
  time-to-event Target: 02. A request holding both kinds names both files (R8). For example,
  tagging a column and deriving a sum together needs 02 and 14.
- **R5** Drawing or saving a Causal graph: 06. Naming a saved graph in a Run file: 02.
- **R6** Whether X makes Y happen, and how sure that is, goes by what X is:
  - a Node, a Causal graph or an effects run's Report, such as staffing, a promotion or a second
    crew member: 06, never 05, even to summarise that Report (its events: R25);
  - a treatment given to some units, such as a coupon, a layout or an oven, which an experiment
    sets at random: 12 alone (R17);
  - a Report's Lead: 15 alone for "why is X worse", possible explanations or blame. 05 with 15
    only when the person also asks what the Report says, such as "does X make it happen?";
  - the Predictor a model relies on most ("is it why"): 05 with 18 (R18).
  Use 05 alone for the strength of a reported difference, a detectable change, an unusual week,
  however sure the person wants to be of it, or a summary of supplied numbers. A group name alone
  does not establish a Lead. Use 11 for a named describe run's tables.
- **R7** Snapshot, rebuild or export published Topics in a notebook: 01 alone, even with an
  existing `export_topics` selection. Editing analysis or report scope, including
  `export_topics`, in a Run file: 02. Reading an overview or prior exposure warning: 05 unless a
  Workflow rule applies. Starting or opening a run, or `run.go()`: 01. For periods, use 01 to
  create the run alone and 22 when the person supplies settings such as the date and grain. For
  an experiment or forecast run: R17 alone. Answering what `run.go()` stopped to ask, and
  carrying on with `run.go()` after it: 04 alone. Reopening a run only to use its model or show
  its Model card: 10 alone (R12), not 01.
- **R10** Choosing or narrowing models, or a model's settings: 08 alone, never with 01 or 02,
  even when the request says what the Target is, that the run finished, or asks what runs again
  after the change; a warning on them: 16 alone, even when the request also names the models to
  fit; a warning on a Model card: 19 (R12). Writing any other Run file section: 02.
- **R11** Asking for a graph, or writing an Analyst note: 09 alone, even a note that cites a
  Report's table. Explaining a Report's graph: 05.
- **R12** Using a model after the run, a prediction file's columns, or a cell showing a Model
  card or any of its fields: 10 alone, even when the cell reopens the run first or the request
  sets a prediction's interval beside a card's. Explaining a pasted Model card's values: 19
  alone, such as its `chosen_by_only`, what a blank gets, a comparison level, an importance "not
  measured", its warning that a fit didn't converge, where to see how the fit ranked, or whether
  its numbers are a reason to drop the model.
- **R13** A run with no Target, or comparing two runs: 11.
- **R14** Writing `effects.what_if`: 02. Reading a what if in an effects run's Report: 06.
- **R15** A Report's interval coverage: 05. A prediction file's interval or set: 10 alone.
- **R16** Drift or unusual rows in an explore run's Report: 05; in a describe run's: 11.
- **R17** An experiment run, but its log (R26): 12; a forecast run: 13.
- **R18** Capability in a Run file's `suite.add`: 02. Reading capability (Cpk), a model's score, drift, the best level or time to event: 05 with 18, "how good is the model" too. The leaderboard's ranking, the search's path, whether the search paid off (even when the request also asks which model's score to report), or a time-to-event (Cox) model's score, Harrell's C: 08 alone.
- **R19** What a word means ("what is a Stand-in model?"): 17 alone, even a word a Report mentions. What the labels beside a Report's results tell the person: the file that reads that part, such as 05 with 18 for the labels beside each level. Doing the task the word belongs to: that task's file.
- **R20** Choosing models: 08. The search, its budget (minutes, or more versions of each model), its rounds (`suite.rounds`, such as searching a Target its first check would stop), no search (each model's plain fit) or a pin keeping one model's fill or Predictors (`suite.pin`): 20 alone, even when the request names models or fills, or says to rank every model or to end with fewer Predictors. Which list a model took and why, such as `"reduced"` for kNN: 20 alone. Only asking which cell carries on a finished run after its edit: 01 alone. 08 beside it only when the list of models fitted (`suite.only` or `suite.add`) changes too.
- **R21** A Clean dataset as a CSV file: 21. A periods run's Run file: 22 alone, its `objective` (question, Target and Predictors), `inputs`, `columns` and `periods`, its search by group too; 02 beside it only for a section 22 doesn't write.
- **R22** Carrying a describe run's "Questions worth asking" into an explore run: 23, not 02 or 11.
- **R23** A Report view, a finding's words for how sure it is ("held up"), its pointer, a `?view=` link, or a page's Notes button (a Reader note) and leaving it out: 05 with 25. Not 25 for prior exposure (05 alone), a week (R6), or whether a model's score was checked on other rows (05 with 18). A cell that copies a Report to give it the button: 01 with 25.
- **R24** Reading what an explore Report says it left out: 26 alone, such as why a Target's search stopped, a model with a score and no rank, or a Predictor classed noise, redundant, interaction-only or uncertain; also whether fewer Predictors do about as well, a size group or a smallest list. Changing the Run file so that it searches anyway: 20 (R20).
- **R25** An effects run's Report on a Node's events ("each further visit", "having been to", hours), keys written two ways, events or Units with no time, "No estimate" within a Segment, or a warning in it: 06 with 27. Its other claims, and drawing the graph: 06 alone.
- **R26** Rows of any run's `run-log.csv`, or who decided what in a run: 28 with 29, or with 30 for a forecast, periods or describe run, even on a dropped model or a column left out. The Report's words on what explore left out: 26.

## Steps

1. **List.** Goal: the Index lines that fit. Action: list each Index line of 00 whose words
   fit the request. Done when listed: if one fits, go to step 3; if two or more, step 2.
2. **Apply.** Goal: one file. Action: apply the Rules, R1 first. Done when one file is left,
   or two for two tasks (R8 in 00); go to step 3.
3. **Reply.** Goal: the files named. Action: reply as 00's Output says. Done when replied.

## Self-check

- **C1** Each file named is the one a fitting rule names, by its full name in 00's The files.
- **C2** A rule saying "alone" left no second file named.
- **C3** Neither 00 nor 24 is named.
