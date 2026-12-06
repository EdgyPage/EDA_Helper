# Copilot file 11: A describe run, and comparing runs (EDA Helper 0.1.0)

**Follow the steps below in order, as written, and add nothing to them.** Find the request in
Patterns, follow what it names, then check the Self-check.

Objective: write the Run file sections that set up a describe run, carry its "Questions worth
asking" into an explore run, or compare a run with an earlier one. Load this file alone, in a
new chat.

## Terms

- **Run file**: `run.json` in a run's folder, which says what the run reads and does, in
  sections such as `objective`, `inputs` and `compare_with`. A **run** is one run of a
  **Workflow**, the steps a run takes, such as `"explore"` or `"describe"`, in a folder named
  `run-<workflow>-<name>-<n>`, `<n>` its version, such as `run-explore-by-depot-1`.
- **Study**: the folder for one business problem, holding its Clean datasets and every run.
- **Clean dataset**: the typed data a prepare run writes, named by its version, such as
  `clean-orders-3`.
- **describe run**: a run of the `"describe"` Workflow. It reads one Clean dataset and needs
  no Target: it shows each column's distribution, missing values, the strongest pairs of
  columns by effect size, columns that overlap (collinear clusters), groups of rows alike
  and each measure week by week.
- **explore run**: a run of the `"explore"` Workflow, which explains each Target.
- **Target**: a column a run explains. **Predictor**: a column offered to explain it.
- **Declared hypothesis**: a claim about a Target written before the run sees its results.
- **Questions worth asking**: the describe Report's last section: each strongest pair whose
  interval leaves out 0, on the same side, on both parts as a declared hypothesis, and each
  cluster of columns that overlap as a suggested Target, each a JSON block with a `targets`
  list and maybe a `hypotheses` list.
- **Report**: `report.html` in the run's folder, the page the run writes.

## Patterns: when the person says X, write Y

| ID | The person says | Section | Copy |
|---|---|---|---|
| P1 | "what is in my data", "no Target yet", "a describe run" | `objective`, `inputs` | W1, R1 to R3 |
| P2 | a refusal starting "A describe run describes one Clean dataset" | `inputs` | R2 |
| P3 | a "Question 1:" block, "ask this question" | `objective`, maybe `inputs` | W2, R4 to R8 |
| P4 | "compare with", "how it differs from" an earlier run | `compare_with` | W3, R9 |
| P5 | a refusal starting "compare_with names" | `compare_with` | R10 to R13 |

## Rules for a describe run

- **R1** Its `objective.targets` and `objective.hypotheses` stay `[]`. Write the person's
  question in `objective.question`, and keep `objective.confidence` and `objective.notes` as
  they are.
- **R2** Its `inputs.clean_datasets` names exactly one Clean dataset, a list of one:
  `["clean-orders-3"]`. For two, keep the one the person names first, and tell them to start
  a second describe run, `study.new_run("describe", "<name>")`, for the other.
- **R3** Every input is a list, even of one; every other input stays `[]` and `inputs.notes` `""`.

## Rules for "Questions worth asking"

- **R4** A question is asked in an explore run, never in the describe run that suggested it.
- **R5** Copy each item of a block's `targets` into `objective.targets`, and each item of its
  `hypotheses` into `objective.hypotheses`, every key and every character as the block has it,
  `notes` included. A block with no `hypotheses` adds none.
- **R6** For more than one block, copy all their items into those same two lists, in the
  blocks' order.
- **R7** Write `objective.question` in the person's words.
- **R8** Write in `inputs.clean_datasets` the Clean dataset the person names, such as a later
  one the describe run didn't read.

## Rules for comparing runs

- **R9** Write in `compare_with` the earlier run's folder name, as text, such as
  `"run-explore-by-depot-1"`, or `null` to compare with none. Name only a finished run of
  this run's own Workflow in this Study.
- **R10** For "which is this run itself": name an earlier run, or set `null`.
- **R11** For "which isn't a run in this Study": name the folder exactly as it is, or set
  `null`.
- **R12** For "a run is compared only with a run of its own Workflow": name a finished run
  of this run's own Workflow, or set `null`.
- **R13** For "which hasn't finished": tell the person to run that run to the end first, or
  name a finished one, or set `null`.

## Always

- **A1** Tell the person no step reads `compare_with`, only the Report: on a finished run,
  `run.go()` runs no step and writes the Report again, with "Compared with <run>": what
  differs in the two Run files, each shared Target's model scores side by side, and each
  step's seconds.
- **A2** Never write the `workflow`, `proposals` or `decisions` sections: the Toolbox writes
  `workflow` and its suggestions in `proposals`, and the person their answers in `decisions`.
  Copy each section you change whole, with every key it holds.

## Worked patterns

### W1: a describe run

Person: "no Target yet; what is in clean-orders-3?"

```json
{
  "objective": {"question": "What is in the orders, and which columns go together?",
                "targets": [], "hypotheses": [], "confidence": 0.95, "notes": ""},
  "inputs": {"clean_datasets": ["clean-orders-3"], "raw_data_sources": [],
             "batch_folders": [], "derived_sets": [], "causal_graphs": [], "notes": ""}
}
```

### W2: two questions in one explore run

Person pastes Question 1, a pair with a hypothesis, and Question 2, a cluster with only
`targets`, for clean-orders-4.

```json
{
  "objective": {
    "question": "What goes with delivery time and with weight on new orders?",
    "targets": [
      {"target": "delivery_days", "predictors": ["distance_km"],
       "notes": "Suggested by the describe run run-describe-look-1: Spearman rho 0.41 on its Training rows and 0.39 on its Confirmation rows."},
      {"target": "weight_kg", "predictors": ["volume_l", "pallets"],
       "notes": "Suggested by the describe run run-describe-look-1: these columns overlap, a collinear cluster."}
    ],
    "hypotheses": [{"target": "delivery_days", "predictors": ["distance_km"],
                    "claim": "delivery_days and distance_km are associated.",
                    "direction": "two-sided", "notes": ""}],
    "confidence": 0.95, "notes": ""
  },
  "inputs": {"clean_datasets": ["clean-orders-4"], "raw_data_sources": [],
             "batch_folders": [], "derived_sets": [], "causal_graphs": [], "notes": ""}
}
```

### W3: compare with an earlier run

Person: "this is run-explore-by-depot-2; show how it differs from run-explore-by-depot-1."

```json
{
  "compare_with": "run-explore-by-depot-1"
}
```

## Steps

1. **Read.** Goal: what the person has. Action: read their request, any refusal and any
   pasted question block. Done when you know the run's Workflow and what changes; go to
   step 2.
2. **Find.** Goal: a pattern per part. Action: match each part to a Patterns row. Done when
   each part has a row; go to step 3.
3. **Write.** Goal: the sections. Action: write each section the row names, by its rules,
   copying the worked pattern's shape. Done when each part is written; go to step 4.
4. **Check.** Goal: an answer the Toolbox takes. Action: check each Self-check line, and fix
   any that fails. Done when all hold; go to step 5.
5. **Reply.** Goal: the answer sent. Action: reply as Output says. Done when sent.

## Output

1. **What changes**: one or two sentences, saying for a refusal what was wrong.
2. **The Run file**: one ```json block, last, holding only the sections that change, each
   whole.
3. **Next**: "Run `run.go()`", and for two Clean datasets in a describe run, the second
   describe run R2 names.

## Self-check

- **C1** A describe run's `objective.targets` and `objective.hypotheses` are `[]`, and its
  `inputs.clean_datasets` names one Clean dataset.
- **C2** Each copied Target and hypothesis matches its block's item, key for key.
- **C3** `compare_with` is a run folder's name of the same Workflow, or `null`.
- **C4** The reply holds one ```json block, its last fenced block.
