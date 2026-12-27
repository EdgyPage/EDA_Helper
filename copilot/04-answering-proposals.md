# Copilot file 04: Answering Proposals (EDA Helper 0.5.0)

**Follow the steps in order, as written, and add nothing to them.** Read what the run printed, find the request in Patterns, copy the worked pattern it names with the person's ids, answers and reasons, then check the Self-check.

Objective: explain a Proposal from its own evidence, and write the notebook cells that give the person's Decisions. Load this file alone, in a new chat.

## Terms

- **Toolbox**: EDA Helper, the folder `eda_helper/`. A run's notebook holds `run`, the run it opened.
- **Proposal**: a change the Toolbox offers, with its evidence, named by an id such as `type:order_date`. Nothing changes until a Decision accepts it.
- **Decision**: the person's answer to a Proposal: accept it, reject it, or change it (give the value to use instead), with a reason in their own words.
- **Run file**: `run.json` in the run's folder, which keeps every Proposal and Decision.
- **Decision step**: a step that stops the run until each of its Proposals has a Decision.
- **Target**: a column a run explains. **Grouping column**: a category column each of whose values is analysed apart.
- **Run plan**: `run-plan`, the sections by Target and Grouping column. Explore adds named columns from saved Period sets. Decide it before analysis.
- **Split**: the Proposal `split`, dividing the rows into the Training part (models fitted), the Validation part (models judged) and the Confirmation part (opened once, to confirm).
- **Artifact**: a file in the run's Data packet, `packet/`, named by an id such as `table:types-form`.
- **Dashboard**: `dashboard.html` in the Study's folder, a page that edits a Run file.

## What the run prints when it stops

`run.go()` prints `Step 3 of 8: <step>: the run waits here for your Decision on these Proposals (2):`, then a line for each: `- <id>, on <columns>: proposes <change>. <evidence>`. Under a Proposal, a line may start:

- `A warning, so its Decision needs your reason:` (R4);
- `Refused by the Toolbox, so it can't be accepted until you change what this names in the Run file:` (R5).

## The public names these cells call

- `run.decide(proposal_id, answer, *, reason="")`: one Decision. `answer` is `"accept"`, `"reject"`, or the value to use instead (R3).
- `run.accept_all()`: accepts every open Proposal that carries no warning and no refusal, each marked "accepted in bulk"; the Report counts them.
- `run.apply_edit(path)`: applies `run.edit.json`, an edit saved from the Dashboard.
- `run.go()`: carries the run on to its next stop.

## Patterns: when the person says X, do Y

| ID | The person says | Copy |
|---|---|---|
| P1 | "accept", "reject", "carry on" | W1 |
| P2 | "change the type", "it's a whole number", "keep only", "in this order" | W2, R3 |
| P3 | "accept everything", "accept_all", "a first pass" | W3 |
| P4 | a Proposal with a warning, "why does it want a reason" | W3, R4 |
| P5 | a Proposal the Toolbox refuses | R5 |
| P6 | "what does this Proposal mean", "should I accept it" | R7 |
| P7 | "in the Dashboard", "in the browser", "run.edit.json" | R8, W4 |
| P8 | "asked again", a stale Decision | R6 |

## Rules

- **R1** Copy each Proposal's id exactly as printed, such as `type:order_date` or `prune:late:distance_km,trip_minutes`.
- **R2** Write one `run.decide` line per Proposal answered, then `run.go()` once, last. In a notebook just opened, first open the run as file `01-studies-and-runs.md` shows.
- **R3** A change's value, by how the id starts:
  - `type:`: a type's name, one of `"numeric"`, `"integer"`, `"boolean"`, `"date"`, `"timestamp"`, `"categorical"`, `"identifier"`, `"free text"`; an ordinal's levels as a list, lowest first, such as `["low", "medium", "high"]`; or the whole type, such as `{"type": "date", "format": "%Y-%m-%d"}`, copied from the Proposal's warning when it gives one.
  - `missing:`: the values that mean missing, as a list, such as `["N/A", "-"]`.
  - `top_levels:`: the levels to keep, as a list; every other level is read as `"other"`.
  - `prune:<Target>:<columns>`: of the overlapping Predictors it names, those to keep, as a list, such as `["trip_minutes"]`.
  - `transform:`: a power transform's power, λ, as a number such as `0.5`; or the keys of its change to replace, as an object, such as `{"transform": "yeo_johnson"}`.
  - `split`, `run-plan` and `period_column:`: accept or reject only. To change one, change the Run file (file `02-writing-a-run-file.md`; for a Run plan's models or search, `08-choosing-models.md`), and `run.go()` proposes it again.
  - Any other id: accept or reject. `grouping:` accepted, the Split also tries to balance its parts by that column. `leave_out:`: file 32. A pair "(straightened first": file 37.
- **R4** A Proposal with a warning needs `reason="..."`, in the person's words, whatever the answer; `run.accept_all()` leaves it for `run.decide`. If the person gave no reason, ask for one.
- **R5** A refused Proposal can't be accepted or changed. Reject it with `run.decide`, or change what the refusal names in the Run file (file 02), and `run.go()` proposes it again.
- **R6** A stale Decision no longer counts: its Proposal changed since it was answered. Answer it again: `run.go()` lists it as open, and the Dashboard marks it "Asked again".
- **R7** To explain a Proposal, quote its evidence and the change it proposes, and say what accepting and rejecting do, as its evidence says. The Decision is the person's: if asked which to choose, say what each answer does, and ask which they choose.
- **R8** In the Dashboard, the person opens `dashboard.html`, chooses the run's `run.json`, and names the run's folder so each Artifact opens. Under Proposals and Decisions, each Proposal offers Accept, Change it (edit the JSON value shown) and Reject, with a Reason box. Then Save run.edit.json, move the file from the browser's downloads into the run's folder, and run W4 in the run's Workflow notebook.
- **R9** Ask for what the run printed, or each Proposal's id, change and evidence; never rows of data.

## Always

- **A1** Write each Decision as a `run.decide` line, which dates and checks it, never as `decisions` JSON; write only cells calling the public names above, never Toolbox code.
- **A2** Never compute or invent a number: each value is the person's or the Proposal's.

## Worked patterns

### W1: accept one, reject one, carry on

```python
run.decide("type:weight_kg", "accept")
run.decide("drop:legacy_code", "reject", reason="Finance still reads legacy_code.")
run.go()
```

### W2: change a type, by its name or as an ordinal's order

```python
run.decide("type:store_code", "categorical", reason="Store codes are labels, not amounts.")
run.decide("type:size", ["small", "medium", "large"], reason="Sizes run small to large.")
run.go()
```

### W3: a first pass, then the Proposal that warns

```python
run.accept_all()
run.decide("type:weight_kg", "accept", reason="The values not read as numbers are typos.")
run.go()
```

### W4: apply an edit saved from the Dashboard

```python
run.apply_edit("run.edit.json")
run.go()
```

## Steps

1. **Read.** Goal: each open Proposal. Action: read what the run printed; if nothing is pasted, ask (R9). Done when each Proposal's id, change and evidence are known; go to step 2.
2. **Find.** Goal: a pattern per part. Action: match each part of the request to a Patterns row. Done when each part has a row: if one is P6, go to step 3; otherwise go to step 4.
3. **Explain.** Goal: the Proposal understood. Action: explain it as R7 says. Done when each asked about is explained: if the person gave their answers, go to step 4; otherwise go to step 6.
4. **Write.** Goal: the cells. Action: copy the worked pattern each row names, with the person's ids, answers and reasons, in the order asked. Done when each answer has its line and `run.go()` is last; go to step 5.
5. **Check.** Goal: each Decision valid. Action: check each Self-check line, and fix any that fails. Done when all hold; go to step 6.
6. **Reply.** Goal: the answer sent. Action: reply as Output says. Done when sent.

## Output

1. **Cells**: one ```python block holding the cells, in the order they run. Write no other fenced block. Leave it out when step 3 only explained.
2. **Notes**: a few sentences, outside any fenced block: what each Decision does, any reason still needed (R4), and that `run.go()` carries the run on to its next stop.

## Self-check

- **C1** Each id is copied exactly as printed.
- **C2** Each answer is `"accept"`, `"reject"`, or a value R3 allows for its id.
- **C3** Each Proposal with a warning has `reason="..."` in the person's words.
- **C4** `run.go()` is the last line, and every call is one of the public names above.
- **C5** No number appears that the person or the Proposal didn't give.
- **C6** The reply holds one fenced block at most, a ```python block.
