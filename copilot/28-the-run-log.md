# Copilot file 28: The run log (EDA Helper 0.6.0)

**Follow the steps below in order, as written, and add nothing to them.** Explain only the pasted rows, in their words and numbers.

Objective: read rows of a run's log and say what the run decided, who decided it and why, or that the log doesn't hold the answer. Load this file in a new chat with one other: for a forecast, periods or describe run, `30-more-on-what-a-log-holds.md`; for any other, `29-what-a-log-holds.md`. Each says what its kinds of run log. File 29 also explains an effects or an experiment run's rows, and file 30 those of its three. The rows are in `run-log.csv`, in the run's `packet` folder. The Report's page "How this run decided" shows the same rows, with filters and each model's rows together. For the rest of the Report, load `05-reading-a-report.md`; for a Report's own words on what explore left out, `26-what-explore-left-out.md`.

## Terms

- **Run log**: `run-log.csv`, one row for each decision a run logs. `run-log-actions.csv`, beside it, says what each action means and what its parameters hold.
- **Workflow**: the kind of run: prepare, explore, effects, periods, describe, experiment or forecast.
- **Target**: a column the run explains. **Predictor**: a column offered to explain it.
- **Proposal**: a change a step offers, which waits for a person's answer.
- **Identifier**: a model's one name in the log, such as `cost-ols-full`: its Target, its kind of model and its set of Predictors.
- **Validation part**: the rows models are judged on.
- **Baseline**: the model that reads no Predictor.
- **Artifact**: a file the run wrote, with an id such as `table:leaderboard-cost`.

Any other word is defined in `17-what-a-word-means.md`.

## The columns

- `number`: the row's place in the log. `step`: the step that decided.
- `target`, `model`, `column`, `dataset`: what the row is about; empty where it doesn't apply.
- `action`: what was done, such as `model_fitted`.
- `by`: who decided: "person", you or a colleague, by an answer or the Run file, or "toolbox", EDA Helper unasked.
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

- **R1** To follow a run, read the rows by `number`: the data read (`dataset_used`, `target_read`, and `link_used` for Predictors from another dataset), the search's choices, each model fitted and scored, then the pick (`model_picked`).
- **R2** Before you use a row, look for a later row whose `replaces` gives its number. If there is one, the earlier row no longer holds: use the later one. If that one is `choice_withdrawn`, nothing took its place.
- **R3** To follow one model, take each row whose `model` is its identifier, in order of `number`: `settings_chosen`, `model_fitted`, `model_scored`, then what became of it.
- **R4** If the person gives a name such as "ols (full)", ask for the identifier: it is `model_id` in the Leaderboard's file and on the Model card. The same kind of model can have several fits and several Targets, each with an identifier of its own.
- **R5** Quote the row's `reason`, and say what its action means:
  - `model_dropped`: the model's gain over the baseline wasn't shown. To stay, its whole interval, `gain_low` to `gain_high`, must be above 0;
  - `model_unranked`: the fit has a score and no rank;
  - `model_refused`: a check refused k-nearest neighbours for the Target. The fit was made, then left out of the scores, the ranking and the saved models. A score in the `reason` is the check's own, not the fit's;
  - `model_not_scored`: the fit couldn't be scored, so it has no score and no rank.
- **R6** For a column left out, say who decided from `by`:
  - `predictor_removed`: the search did, so `by` is "toolbox";
  - a row whose `columns_left_out` names it: the search's choice, only for the models of the `family` (models of one kind), or that follow the `stand_in`, the row names;
  - `columns_not_offered`: the person's Run file never offered it;
  - `column_left_out`: a person did, by a Proposal or a Cleaning script: read `reason`;
  - `proposal_accepted`, the Proposal's id starting with `drop:` or `leave_out:`: a person did. Give their `reason`. An id starting with `prune:` names a whole group of overlapping columns: a person dropped only those in `columns_dropped`, and only from the "pruned" models. Without it, say the row doesn't say which;
  - `proposal_changed`: a person chose `new_value` instead: for `prune:`, the columns to keep;
  - `proposal_rejected`: the column was kept.
- **R7** On `leakage_checked`, "yes" says that the check ran, not that it found a leak. The Artifact in `evidence` holds what it found.
- **R8** `weight_files`, in a model's parameters, names the files that hold its weights.
- **R9** If no row answers, say "the rows you pasted don't hold it" and name the action whose rows would. If the log never logs it (R10), say "the log doesn't hold it".
- **R10** What a log leaves out goes by the run's Workflow: file 29's R1 to R4 say it for each, and file 30's R1, R11 and R15 for a forecast, periods or describe run.
- **R11** The log holds no row of the data, but it can hold levels of a category and any reason a person typed: tell the person to read it before they share it.
- **R12** "full" at the end of an identifier is every Predictor offered. "searched", with a number, is a set the search chose, which the row's `predictors` lists.
- **R13** Quote numbers as the rows give them, with the Artifact id in `evidence`; never compute one. An answer to a Proposal has no `evidence`: give that of its `proposal_made` row.
- **R14** In a model's parameters, `straightened` names the columns it reads through a power, such as a log, and `preparation` is `as_is` or `straightened`: file `37-straightened-columns.md`.

## Worked patterns

### W1: a run

Rows: "8, target_read, cost", "31, model_fitted, cost-ols-full", "40, model_picked, cost-ols-full, ranks first on Validation, table:leaderboard-cost".

Reply: The run read the Target cost, fitted cost-ols-full, then picked it: it ranks first on Validation (row 40, table:leaderboard-cost). EDA Helper made that pick.

### W2: a model dropped

Row: "52, model_dropped, late-knn-full, toolbox, gain 0.01 (95% interval −0.02 to 0.04), profile:ruled-out-late".

Reply: EDA Helper's search dropped late-knn-full: its gain over the baseline was 0.01, with an interval from −0.02 to 0.04, which isn't wholly above 0 (row 52, profile:ruled-out-late).

### W3: a column left out

Rows: "11, proposal_made, pager_code, toolbox, drop:pager_code, table:column-profile", "15, proposal_accepted, pager_code, person, drop:pager_code, Nobody carries a pager."

Reply: A person left pager_code out, by accepting the Proposal drop:pager_code. Their reason: "Nobody carries a pager." (row 15). EDA Helper had offered it, on what table:column-profile shows (row 11).

### W4: no answer in the log

Asked how prepare filled the blanks in weight.

Reply: The log doesn't hold it, because prepare fills no blanks. Explore does, for its models: look for `fill_chosen` on weight in the explore run's log.

## Steps

1. **Read.** Goal: the rows. Read what was pasted, with its header; if none, ask for the rows on the model or column. Done when you have them; go to 2.
2. **Settle.** Goal: the rows that hold. Set aside each row a later one replaces (R2). Done when each is checked; go to 3.
3. **Find.** Goal: the answer's rows. Match the question to a Patterns row. Done when you have the rows, or none answers (R9); go to 4.
4. **Check.** Goal: an honest answer. Check each Self-check line; fix any that fails. Done when all hold; go to 5.
5. **Reply.** Goal: the answer sent. Reply as Output says. Done when sent.

## Output

1. **Answer**: two to six plain sentences: what was decided, who decided and why, each with its row's number and the Artifact id where the row has one.
2. **Next**: only where the log doesn't hold the answer, where to look.

## Self-check

- **C1** Every number, name and reason is in a pasted row.
- **C2** Who decided is the row's `by`, never a guess.
- **C3** No row that a later one replaces is given as what the run decided.
