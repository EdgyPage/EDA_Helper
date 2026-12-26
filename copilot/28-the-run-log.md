# Copilot file 28: The run log (EDA Helper 0.5.0)

**Follow the steps below in order, as written, and add nothing to them.** Explain only the
pasted rows, in their words and numbers.

Objective: read rows of a run's log and say what the run decided, who decided it and why, or that
the log doesn't hold the answer. Load this file in a new chat. The rows are in `run-log.csv`, in the
run's `packet` folder. The Report's page "How this run decided" shows the same rows, with filters
and each model's rows together. For the rest of the Report, load `05-reading-a-report.md`; for a
Report's own words on what explore left out, `26-what-explore-left-out.md`.

## Terms

- **Run log**: `run-log.csv`, one row for each decision a run logs. `run-log-actions.csv`, beside
  it, says what each action means and what its parameters hold.
- **Workflow**: the kind of run: prepare, explore, effects, periods, describe, experiment or
  forecast.
- **Target**: a column explore explains. **Predictor**: a column offered to explain it.
- **Proposal**: a change a step offers, which waits for a person's answer.
- **Identifier**: a model's one name in the log, such as `cost-ols-full`: its Target, its kind of
  model and its set of Predictors.
- **Leaderboard**: a Target's models, best first. **Model card**: one model's record.
- **Validation part**: the rows models are judged on.
- **Baseline**: the model that reads no Predictor.
- **Search**: explore's comparison of ways to prepare and fit models, one choice at a time.
- **Segment**: a group of rows analysed on its own. **Lead**: a place, such as a Segment, worth
  looking into in person; never a finding.
- **Period**: a span of time whose Predictors differ from those beside it.
- **Cleaning script**: a short Python file you write to fix Raw data before prepare types it.
- **Artifact**: a file the run wrote, with an id such as `table:leaderboard-cost`.

## The columns

- `number`: the row's place in the log. `step`: the step that decided.
- `target`, `model`, `column`, `dataset`: what the row is about; empty where it doesn't apply.
- `action`: what was done, such as `model_fitted`.
- `by`: who decided: "person", you or a colleague, or "toolbox", EDA Helper.
- `answer`: what was chosen, where the action has an answer.
- `parameters`: the details, each by its name.
- `reason`: why, in words. `evidence`: the id of the Artifact behind it.
- `replaces`: the `number` of an earlier row that this later row overrules.

## Patterns: when the person says X, do Y

| ID | The person says | Do |
|---|---|---|
| P1 | "what did this run do", "walk me through it" | W1, R1, R2 |
| P2 | "what happened to this model" | R3, R4 |
| P3 | "why was this model dropped", "why has it no rank" | W2, R5 |
| P4 | "who left this column out", "why isn't X used" | W3, R6 |
| P5 | "did it check for leakage" | R7 |
| P6 | "which file holds the model" | R8 |
| P7 | "where does it say how blanks were filled", any answer the rows lack | W4, R9, R10 |
| P8 | "can I send this log" | R11 |

## Rules

- **R1** To follow a run, read the rows by `number`: the data read (`dataset_used`,
  `target_read`), the search's choices, each model fitted and scored, then the pick
  (`model_picked`).
- **R2** Before you use a row, look for a later row whose `replaces` gives its number. If there is
  one, the earlier row no longer holds: use the later one. If that one is `choice_withdrawn`,
  nothing took its place.
- **R3** To follow one model, take each row whose `model` is its identifier, in order of `number`:
  `settings_chosen`, `model_fitted`, `model_scored`, then what became of it.
- **R4** If the person gives a name such as "ols (full)", ask for the identifier: it is `model_id`
  in the Leaderboard's file and on the Model card. The same kind of model can have several
  fits and several Targets, each with an identifier of its own.
- **R5** If the row is `model_dropped`, the model's gain over the baseline wasn't shown: its whole
  interval, `gain_low` to `gain_high`, must be above 0 to stay. Quote the row's `reason`. If it is
  `model_unranked`, the fit has a score and no rank. If it is `model_refused`, it was never fitted.
- **R6** For a column left out, say who decided from `by`. If the row is `predictor_removed`, the
  search did, and `by` is "toolbox". If it is `proposal_accepted` for a Proposal whose id starts
  with `drop:` or `leave_out:`, a person did: give their `reason`. If the id starts with `prune:`,
  it names a whole group of overlapping columns: a person dropped only those in the parameter
  `columns_dropped`, and only from the "pruned" models. If that parameter isn't there, say the row
  doesn't say which was dropped. If the row is `proposal_changed`, a person chose `new_value`
  instead: for `prune:`, the columns to keep. If it is `proposal_rejected`, the column was kept.
- **R7** On `leakage_checked`, "yes" says that the check ran, not that it found a leak. The
  Artifact in `evidence` holds what it found.
- **R8** `weight_files`, in a model's parameters, names the files that hold its weights.
- **R9** If no pasted row answers, say "the rows you pasted don't hold it" and name the action
  whose rows would. If the log never logs it (R10), say "the log doesn't hold it".
- **R10** What a log leaves out goes by the run's Workflow:
  - explore: its log doesn't hold each group of settings tried and not taken, or what the steps on
    tests, Segments and Leads chose;
  - prepare: its log doesn't hold how blanks were filled, the types chosen, how the data was split,
    or what a Cleaning script changed: look in the Report;
  - effects: its log doesn't hold what an estimate adjusts for: look in the Report;
  - experiment: its log doesn't hold how each effect was fitted: look in the Report;
  - describe: its log doesn't hold the distributions chosen: look in the Report;
  - periods: its log doesn't hold which Periods were kept: look in the Report;
  - forecast: its log doesn't hold which method was kept: look in the Report.
- **R11** The log holds no row of the data, but it can hold levels of a category and any reason a
  person typed: tell the person to read it before they share it.
- **R12** "full" at the end of an identifier is every Predictor offered. "searched", with a number,
  is a set the search chose, which the row's `predictors` lists.
- **R13** Quote numbers as the rows give them, with the Artifact id in `evidence`; never compute
  one.

## Worked patterns

### W1: a run

Rows: "8, target_read, cost", "31, model_fitted, cost-ols-full", "40, model_picked, cost-ols-full,
ranks first on Validation, table:leaderboard-cost".

Reply: The run read the Target cost, fitted cost-ols-full, then picked it: it ranks first on
Validation (row 40, table:leaderboard-cost). EDA Helper made that pick.

### W2: a model dropped

Row: "52, model_dropped, late-knn-full, toolbox, gain 0.01 (95% interval −0.02 to 0.04),
profile:ruled-out-late".

Reply: EDA Helper's search dropped late-knn-full: its gain over the baseline was 0.01, with an
interval from −0.02 to 0.04, which isn't wholly above 0 (row 52, profile:ruled-out-late).

### W3: a column left out

Row: "12, proposal_accepted, fax_number, person, drop:fax_number, Nobody sends a fax."

Reply: A person left fax_number out, by accepting the Proposal drop:fax_number. Their reason:
"Nobody sends a fax." (row 12).

### W4: no answer in the log

Asked how prepare filled the blanks in weight.

Reply: The log doesn't hold it: a prepare run logs the Proposals and your answers, not how it filled
blanks. Look in the run's Report, on its page "Data preparation".

## Steps

1. **Read.** Goal: the rows. Read what was pasted, with its header; if none, ask for the rows on
   the model or column. Done when you have them; go to 2.
2. **Settle.** Goal: the rows that hold. Set aside each row a later one replaces (R2). Done when
   each is checked; go to 3.
3. **Find.** Goal: the answer's rows. Match the question to a Patterns row. Done when you have the
   rows, or none answers (R9); go to 4.
4. **Check.** Goal: an honest answer. Check each Self-check line; fix any that fails. Done when all
   hold; go to 5.
5. **Reply.** Goal: the answer sent. Reply as Output says. Done when sent.

## Output

1. **Answer**: two to six plain sentences: what was decided, who decided and why, each with its
   row's number and the Artifact id where the row has one.
2. **Next**: only where the log doesn't hold the answer, where to look.

## Self-check

- **C1** Every number, name and reason is in a pasted row.
- **C2** Who decided is the row's `by`, never a guess.
- **C3** No row that a later one replaces is given as what the run decided.
