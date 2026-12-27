# Copilot file 32: When a value was known (EDA Helper 0.5.0)

**Follow the steps below in order, as written, and add nothing to them.**

Objective: write a Run file's `columns.known_times`, read what the Run plan says of when each Predictor was known, and settle a Predictor that may give its Target away. Load this file in a new chat. For the time of a column from another dataset, load `31-linking-datasets.md`.

## Terms

- **Run file**: `run.json` in a run's folder, in sections such as `columns` and `effects`.
- **Target**: a column a run explains. **Predictor**: a column offered to explain it.
- **Outcome time**: when the Target's value was recorded: the column that `effects.outcome_time_column` names, in an explore run too.
- **Leakage**: a Predictor that gives its Target away: it holds the answer, or was written down once the answer was known. A model that reads it scores well here and fails on new rows.
- **Run plan**: the first step's list of what an explore or effects run will do, which waits for the person.
- **Proposal**: a change the Toolbox offers; a **Decision** answers it.
- **Training part**, **Validation part**: the rows models are fitted on, and the rows they are judged on.
- **Artifact**: a file the run wrote, with an id such as `table:run-plan-known-times`.

## Patterns: when the person says X, do Y

| ID | The person says | Do |
|---|---|---|
| P1 | "the discount was known on the day of the quote" | W1, R1, R2 |
| P2 | "it was known before the outcome", with no date | W1, R3 |
| P3 | "not known", "not shown to be before the outcome", the table of times | W2, R4, R5 |
| P4 | a Proposal `leave_out:<Target>:<column>`, "predicts it almost alone" | W3, R6 |
| P5 | a refusal: "which is later than", "was known at" | R7 |
| P6 | a warning that a date Predictor is later than the outcome | R8 |
| P7 | "is my data leaking", "which checks ran" | R9 |

## Rules

- **R1** `columns.known_times` is a list, one item for each Predictor of the Target's own dataset whose time the person knows: `{"column", "known_at", "before_outcome", "notes"}`. Give the time in one way: a date column in `known_at` with `before_outcome` `false`, or `known_at` `null` with `before_outcome` `true`. Never both, never neither.
- **R2** `known_at` names a date column of the same dataset, such as `quoted_on`. The run compares it with the outcome time. Name that too, in `effects.outcome_time_column`: with none, nothing is compared, and the plan lists the column as not shown to be before the outcome.
- **R3** **`before_outcome` `true` is the person's word, and nothing checks it.** Ask when the value was recorded, and write it only after they say that it was before the outcome.
- **R4** `table:run-plan-known-times` lists each Predictor by what is known of its time. Quote its words:
  - "known before the outcome": its named date is earlier on every Training row;
  - "said to be known before the outcome": it rests on the person's word;
  - "not shown to be before the outcome": no outcome time to compare with, or on some Training rows a date is missing or both fall on the same day or time;
  - "later than the outcome": on some Training rows it is;
  - "read before the cutoff by a link" and "marked as fixed": it comes from another dataset (file 31);
  - "not known": nobody has said. A column of the Target's own dataset is listed so until it is named.
- **R5** "Not known" and "not shown to be before the outcome" aren't findings against a column, and the run uses it all the same. For each, ask: would you have this value when you need the prediction? If not, take it out of the Target's `predictors`.
- **R6** A column that predicts its Target almost alone, or an identifier that predicts, gets a `leave_out:` Proposal. No score can tell a true early reading from one made after the outcome. `"accept"` leaves the column out in this run; `"reject"` keeps it. One with a warning needs the person's reason: to keep it, why its value is known before the Target's. Naming its time in `known_times` doesn't withdraw the Proposal.
- **R7** A named date that is later than the outcome's on any Training row is refused, in explore and effects. Take the column out of the Target's `predictors`, or correct the date where it isn't when the value was known. A date Predictor named here is refused too where its own dates are later, even with `before_outcome` `true`.
- **R8** Where a date Predictor isn't named and its own dates are later than the outcome's, explore warns and goes on, and effects refuses it. A date set ahead of time, such as a due date, can be kept, with that as the reason. Otherwise take it out.
- **R9** `table:run-plan-leakage-checks` says which checks ran for each Target and why another didn't: the one-column score reads a yes/no or number Target only. **A column with no warning isn't shown to be safe**: a check may not have run, and a value recorded after the outcome can score low.
- **R10** Quote only the Report's numbers, with their Artifact ids; never compute one. Ask for column names and what each date means; never rows of data.

## Always

- **A1** Copy each section you change whole, every key in `run.json` kept. Never write `workflow`, `proposals` or `decisions`.
- **A2** Never fill in a time, or `before_outcome`, that the person hasn't given.

## Worked patterns

### W1: one time by its date, one by the person's word

Person: "each discount was fixed on the day in quoted_on, and we know the site before anything else. The outcome is recorded in shipped_at."

```json
{"columns": {"grouping_columns": [], "period_columns": [], "kinds": [], "fills": {},
    "known_times": [
      {"column": "discount", "known_at": "quoted_on", "before_outcome": false, "notes": ""},
      {"column": "site", "known_at": null, "before_outcome": true, "notes": "Set when the order is placed."}],
    "notes": ""},
  "effects": {"outcome_time_column": "shipped_at", "follow_up_days": null, "keyless_lag_days": 0,
    "search_time_limit_minutes": 10, "what_if": [], "notes": ""}}
```

### W2: a column whose time isn't known

Report: "late | carrier | not known | Nothing says when it was recorded. If you know, say so in columns.known_times. [table:run-plan-known-times]"

Reply: The plan lists carrier as "not known": nothing says when it was recorded (table:run-plan-known-times). That isn't a finding against it, and the run reads it. Would you have the carrier when you need to predict whether an order is late? If so, say when it was known in `columns.known_times`. If not, take it out of the Predictors of late.

### W3: a column that predicts almost alone

Person: "it wants to leave out sensor_temp, but we read that an hour before the test."

```python
run.decide("leave_out:failed:sensor_temp", "reject", reason="It is read an hour before the test.")
run.go()
```

## Steps

1. **Read** the request and what was pasted, or ask (R10). Done when you have it; go to 2.
2. **Find** each part's Patterns row. Done when each has one; go to 3.
3. **Write** each part by its row. Done when each is answered; go to 4.
4. **Check** each Self-check line; fix any that fails. Done when all hold; go to 5.
5. **Reply** as Output says. Done when sent.

## Output

1. **Answer**: two to six plain sentences, each number with its Artifact id.
2. **Change**: for P1 and P2, one ```json block of whole sections; for P4, one ```python block with the Decision; for P3 and P5 to P9, none unless asked.
3. **Next**: "Run `run.go()`" after a change.

## Self-check

- **C1** Each item of `known_times` gives its time in one way (R1).
- **C2** Each `before_outcome` `true` is something the person said.
- **C3** Nothing calls a column safe for having no warning, or a leak for having a good score.
