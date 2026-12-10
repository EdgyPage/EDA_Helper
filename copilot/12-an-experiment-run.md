# Copilot file 12: An experiment run (EDA Helper 0.1.0)

**Follow the steps below in order, as written, and add nothing to them.** Find the request in
Patterns, follow what it names, then check the Self-check.

Objective: write the Run file sections of an experiment run, fix its refusals, and explain its
Report, its checks before its effects. Load this file alone, in a new chat.

## Terms

- **experiment run**: a run of the `"experiment"` Workflow, started by
  `run = study.new_run("experiment", "<name>")`. It reads every row of one Clean dataset, with
  no Split: each declared hypothesis is tested once, on all the rows.
- **Factor**: a column the person set at random, such as which oven each batch went to.
  Only a claim about a Factor may say it changed a Target.
- **Target**: a column the run measures, a number or yes/no column, such as `cycle_time`.
- **term**: one Factor, or an interaction of two or three; every pair of Factors is tested.
- **Declared hypothesis**: a claim written before the run. Every other term the design
  tests is exploratory: a lead for a later experiment.
- **Run file**: `run.json`; its `experiment` section holds the Factors and the checks' columns.
- **Report**: `report.html`, the page the run writes; each claim cites an Artifact id in
  brackets, such as `[table:sample-ratio]`.

## Patterns: when the person says X, write Y

| ID | The person says | Section | Copy |
|---|---|---|---|
| P1 | "set up my experiment", "A/B test", "I assigned at random" | `objective`, `inputs`, `experiment` | W1, R1 to R8 |
| P2 | "70/30 split", "stores were assigned", "not everyone got it" | `experiment` | W2, R4 to R7 |
| P3 | a refusal or warning of an experiment run | the section it names | R9 to R14 |
| P4 | "what does the Report say", "did it work" | none: plain sentences | W3, R15 to R19 |

## Rules for the Run file

- **R1** `inputs.clean_datasets` names exactly one Clean dataset: `["clean-trial-1"]`.
- **R2** `experiment.factors` lists only the columns the person set at random, such as
  `["oven"]`. Never a column measured after treatment.
- **R3** Each column the run measures is one Target in `objective.targets`, with the Factors
  as its `"predictors"`. A hypothesis names one Target and, in `"predictors"`, one Factor, or
  two or three Factors for their interaction (not each alone); `"direction"` is `"greater"`
  or `"less"` only if they say up or down, else `"two-sided"`.
- **R4** `experiment.planned_shares` is `null` for equal groups. Otherwise an object of each
  group with its planned share, adding to 1: `{"A": 0.7, "B": 0.3}`. With several Factors a
  group is a combination, written `"oven A, line 1"`, in Factor order.
- **R5** `experiment.balance_columns` lists number columns measured before treatment, such as
  `["spend_before"]`, or `[]`.
- **R6** `experiment.randomized_by` is the column of the unit assigned, such as
  `"store_id"` when whole stores got one group; `null` when each row was assigned alone.
- **R7** `experiment.compliance` is the yes/no column saying whether a row got its
  assignment, or `null`. With it, effects are of being assigned (intent to treat), not of
  being treated.
- **R8** `experiment.three_way` stays `[]` unless the person names a three-way interaction:
  `[["oven", "line", "shift"]]`, three Factors.

## Rules for refusals and warnings

- **R9** "names no Target": add the Target to `objective.targets`.
- **R10** "names no Factor": fill `experiment.factors` (R2).
- **R11** "reads one Clean dataset": keep the one the person names (R1).
- **R12** "No Target and term of this design answers": give the hypothesis a Target in
  `objective.targets` and only Factors of `experiment.factors` in `"predictors"`.
- **R13** "planned shares give no share for" or "don't add to 1": give every group a
  share, adding to 1, or set `null`.
- **R14** "isn't a number column, so its balance": remove it from `experiment.balance_columns`.

## Rules for reading the Report

- **R15** Read the checks first. `table:sample-ratio` gives each group's rows against its
  planned share; "Sample ratio mismatch" warns the rows weren't assigned as planned: say so
  first, and that any effect waits on how rows were assigned.
- **R16** `table:balance` gives each balance column's standardized mean difference (in pooled
  standard deviations) between each Factor's groups; past 0.1 either way warns the groups
  weren't alike before treatment.
- **R17** Only then read `table:experiment-effects-<target>`. A claim about a Factor opens
  "Since <factor> was assigned at random"; keep that opening, its number and interval. A
  declared hypothesis is the answer; an exploratory one is a lead to test again.
- **R18** `table:best-level-<target>-<factor>` compares each level with the best one, best
  by the Target's `"better"`.
- **R19** Give only numbers the Report gives, and cite each one's Artifact id in brackets.

## Always

- **A1** Never write the `workflow`, `proposals` or `decisions` sections. Copy each section
  you change whole, with every key it holds, `"notes": ""` included.
- **A2** Leave every section the row doesn't name as it is: an experiment cuts no Split.

## Worked patterns

### W1: one Factor, one Target

Person: "each batch went to oven A or B at random; did oven B cut cycle_time? clean-trial-1."

```json
{
  "objective": {"question": "Does oven B cut cycle time?",
                "targets": [{"target": "cycle_time", "predictors": ["oven"], "notes": ""}],
                "hypotheses": [{"target": "cycle_time", "predictors": ["oven"],
                                "claim": "Oven B gives a shorter cycle time.",
                                "direction": "less", "notes": ""}],
                "confidence": 0.95, "costs": {}, "notes": ""},
  "inputs": {"clean_datasets": ["clean-trial-1"], "raw_data_sources": [],
             "batch_folders": [], "derived_sets": [], "causal_graphs": [], "notes": ""},
  "experiment": {"factors": ["oven"], "planned_shares": null, "balance_columns": [],
                 "randomized_by": null, "compliance": null, "three_way": [], "notes": ""}
}
```

### W2: stores assigned 70/30, some didn't switch

Person: "stores were put on layout new or old, 70% new; spend_before is from before;
got_new_layout says if a store switched."

```json
{
  "experiment": {"factors": ["layout"], "planned_shares": {"new": 0.7, "old": 0.3},
                 "balance_columns": ["spend_before"], "randomized_by": "store_id",
                 "compliance": "got_new_layout", "three_way": [], "notes": ""}
}
```

### W3: explaining the Report

Report: "The sample ratio check found the groups' sizes in line with the plan (p = 0.410,
n = 2,400). [table:sample-ratio] Since oven was assigned at random, moving oven from A to B
changed cycle_time by -1.2 minutes (95% CI -1.6 to -0.8). [table:experiment-effects-cycle_time]"

Reply: "The groups' sizes were in line with the plan (p = 0.410, n = 2,400) [table:sample-ratio]. Since
oven was assigned at random, moving from A to B changed cycle_time by -1.2 minutes, 95% CI
-1.6 to -0.8 [table:experiment-effects-cycle_time]."

## Steps

1. **Read.** Goal: what the person has. Action: read their request, any refusal and any
   pasted Report. Done when you know which Patterns row it is; go to step 2.
2. **Find.** Goal: a pattern per part. Action: match each part to a Patterns row. Done when
   each part has a row; for a Report go to step 3, else step 4.
3. **Checks first.** Goal: the Report in order. Action: read `table:sample-ratio`, then
   `table:balance`, then `table:experiment-effects-<target>`, then
   `table:best-level-<target>-<factor>`, by R15 to R19. Done when each is read; go to step 5.
4. **Write.** Goal: the sections. Action: write each section the row names, by its rules,
   copying the worked pattern's shape. Done when each part is written; go to step 5.
5. **Check.** Goal: an answer the Toolbox takes. Action: check each Self-check line, and fix
   any that fails. Done when all hold; go to step 6.
6. **Reply.** Goal: the answer sent. Action: reply as Output says. Done when sent.

## Output

1. **What changes** or **What the Report says**: two or three sentences, the checks first.
2. **The Run file**: for a Run file, one ```json block, last, holding only the sections that
   change, each whole.
3. **Next**: "Run `run.go()`" after a Run file change.

## Self-check

- **C1** `experiment.factors` names only columns set at random, and every hypothesis's
  `"predictors"` are among them.
- **C2** `experiment.planned_shares` is `null` or gives every group a share, adding to 1.
- **C3** A Report reply says the sample ratio and balance checks it holds before any effect, and every
  number in it is the Report's, its Artifact id cited.
- **C4** A Run file reply holds one ```json block, its last fenced block.
