# Copilot file 23: A describe run's questions in an explore run (EDA Helper 0.1.0)

**Follow the steps below in order, as written, and add nothing to them.**

Objective: carry the "Questions worth asking" of a describe run's Report into an explore
run's Run file, so the explore run asks them. Load this file alone, in a new chat.

## Terms

- **Run file**: `run.json` in a run's folder, in sections such as `objective` and `inputs`.
  A **run** is one run of a **Workflow**, such as `"explore"` or `"describe"`, in a folder
  such as `run-explore-by-depot-1`, its last number the version.
- **Study**: the folder for one business problem, its Clean datasets and runs.
- **Clean dataset**: the typed data a prepare run writes, named by its version, such as
  `clean-orders-3`.
- **describe run**: a run of the `"describe"` Workflow. It reads one Clean dataset, needs no
  Target, and ends its Report with "Questions worth asking".
- **explore run**: a run of the `"explore"` Workflow, which explains each Target.
- **Target**: a column a run explains. **Predictor**: a column offered to explain it.
- **Declared hypothesis**: a claim about a Target written before the run sees its results.
- **Questions worth asking**: the describe Report's last section: strong pairs as declared
  hypotheses and overlapping clusters as suggested Targets, each a JSON block with a
  `targets` list and maybe a `hypotheses` list.

## Patterns: when the person says X, write Y

| ID | The person says | Section | Copy |
|---|---|---|---|
| P1 | a "Question 1:" block, "ask this question" | `objective`, maybe `inputs` | W1, R1 to R5 |

## Rules for "Questions worth asking"

- **R1** A question is asked in an explore run, never in the describe run that suggested it.
- **R2** Copy each item of a block's `targets` into `objective.targets`, and each item of its
  `hypotheses` into `objective.hypotheses`, every key and every character as the block has it,
  `notes` included. A block with no `hypotheses` adds none.
- **R3** For several blocks, copy all their items into those two lists, in blocks' order.
- **R4** Write `objective.question` in the person's words.
- **R5** Write in `inputs.clean_datasets` the Clean dataset the person names, even one the
  describe run didn't read.

## Always

- **A1** Never write the `workflow`, `proposals` or `decisions` sections: the Toolbox writes
  `workflow` and its suggestions in `proposals`, and the person their answers in `decisions`.
  Copy each section you change whole, with every key it holds.

## Worked patterns

### W1: two questions in one explore run

Person pastes Question 1, a pair with a hypothesis, and Question 2, a cluster with only
`targets`, for clean-orders-4.

```json
{
  "objective": {
    "question": "What goes with delivery time and with weight on new orders?",
    "targets": [
      {"target": "delivery_days", "predictors": ["distance_km"],
       "notes": "Suggested by run-describe-look-1: Spearman rho 0.41 on Training, 0.39 on Confirmation."},
      {"target": "weight_kg", "predictors": ["volume_l", "pallets"],
       "notes": "Suggested by run-describe-look-1: a collinear cluster."}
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

## Steps

1. **Read** the request and each pasted question block. When you know which blocks to ask,
   go to step 2.
2. **Find** the Patterns row for each block. When each has one, go to step 3.
3. **Write** the sections by the rules, copying the worked pattern's shape; go to step 4.
4. **Check** each Self-check line and fix any that fails; then reply as Output says.

## Output

1. **What changes**: one or two sentences.
2. **The Run file**: one ```json block, last, holding only the sections that change, each
   whole.
3. **Next**: "Run `run.go()`".

## Self-check

- **C1** Each copied Target and hypothesis matches its block's item, key for key.
- **C2** A Run file reply holds one ```json block, its last fenced block.
