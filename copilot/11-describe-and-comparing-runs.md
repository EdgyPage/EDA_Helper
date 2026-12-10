# Copilot file 11: A describe run, and comparing runs (EDA Helper 0.1.0)

**Follow the steps below in order, as written, and add nothing to them.**

Objective: write the Run file sections that set up a describe run, carry its "Questions worth
asking" into an explore run, or compare a run with an earlier one, and read their Reports.
Load this file alone, in a new chat.

## Terms

- **Run file**: `run.json` in a run's folder, in sections such as `objective`, `inputs` and
  `compare_with`. A **run** is one run of a **Workflow**, such as `"explore"` or
  `"describe"`, in a folder such as `run-explore-by-depot-1`, its last number the version.
- **Study**: the folder for one business problem, its Clean datasets and runs.
- **Clean dataset**: the typed data a prepare run writes, named by its version, such as
  `clean-orders-3`.
- **describe run**: a run of the `"describe"` Workflow. It reads one Clean dataset and needs
  no Target: it shows each column's distribution, missing values, strongest pairs,
  overlapping columns (collinear clusters), groups of rows alike, each measure week by week,
  and the tables R14 reads.
- **explore run**: a run of the `"explore"` Workflow, which explains each Target.
- **Target**: a column a run explains. **Predictor**: a column offered to explain it.
- **Declared hypothesis**: a claim about a Target written before the run sees its results.
- **Questions worth asking**: the describe Report's last section: strong pairs as declared
  hypotheses and overlapping clusters as suggested Targets, each a JSON block with a
  `targets` list and maybe a `hypotheses` list.
- **Split**: how a run cuts its rows into Training, Validation (where models are compared)
  and Confirmation parts.
- **Report**: `report.html` in the run's folder, the page the run writes.

## Patterns: when the person says X, write Y

| ID | The person says | Section | Copy |
|---|---|---|---|
| P1 | "what is in my data", "no Target yet", "a describe run" | `objective`, `inputs` | W1, R1 to R3 |
| P2 | a refusal starting "A describe run describes one Clean dataset" | `inputs` | R2 |
| P3 | a "Question 1:" block, "ask this question" | `objective`, maybe `inputs` | W2, R4 to R8 |
| P4 | "compare with", "how it differs from" an earlier run | `compare_with` | W3, R9 |
| P5 | a refusal starting "compare_with names" | `compare_with` | R10 to R13 |
| P6 | describe's partial correlations, unusual rows or drift | none: sentences | R14 |
| P7 | "Compared with": the paired difference, or why there is none | none: sentences | R15, R16 |

## Rules for a describe run

- **R1** Its `objective.targets` and `objective.hypotheses` stay `[]`. Write the person's
  question in `objective.question`; keep `objective.confidence` and `objective.notes`.
- **R2** Its `inputs.clean_datasets` names exactly one Clean dataset, as
  `["clean-orders-3"]`. For two, keep the one the person names first, and tell them to start
  a second describe run, `study.new_run("describe", "<name>")`, for the other.
- **R3** Every input is a list, even of one; every other input stays `[]` and `inputs.notes` `""`.

## Rules for "Questions worth asking"

- **R4** A question is asked in an explore run, never in the describe run that suggested it.
- **R5** Copy each item of a block's `targets` into `objective.targets`, and each item of its
  `hypotheses` into `objective.hypotheses`, every key and every character as the block has it,
  `notes` included. A block with no `hypotheses` adds none.
- **R6** For several blocks, copy all their items into those two lists, in blocks' order.
- **R7** Write `objective.question` in the person's words.
- **R8** Write in `inputs.clean_datasets` the Clean dataset the person names, even one the
  describe run didn't read.

## Rules for comparing runs

- **R9** Write in `compare_with` the earlier run's folder name, as text, such as
  `"run-explore-by-depot-1"`, or `null` for none: only a finished run of this run's own
  Workflow in this Study.
- **R10** For "which is this run itself": name an earlier run, or set `null`.
- **R11** For "which isn't a run in this Study": name the folder exactly, or set `null`.
- **R12** For "a run is compared only with a run of its own Workflow": name a finished run
  of this run's Workflow, or set `null`.
- **R13** For "which hasn't finished": tell the person to run it to the end first, name a
  finished one, or set `null`.

## Rules for reading these Reports

- **R14** describe adds `table:gaussian-graphical-model`, each pair of number columns'
  partial correlation with the other number columns held fixed; `table:unusual-rows`,
  the Training rows least like the rest, by isolation forest or robust Mahalanobis
  distance; and drift, `table:psi-between-parts` and `table:psi-between-years`, each
  column's population stability index between parts or years. Cite each id; say what it
  shows, not why.
- **R15** When both runs read the same Clean dataset and Split settings, "Compared with"
  adds the paired difference: both runs' models predict the same Validation rows, each
  difference is the newer run's score less the earlier's, with its interval. Give its
  caveat: both runs chose their models on these rows, so each run's own score may be
  slightly flattering.
- **R16** Otherwise the Report says "The runs can't be compared row by row": they read
  different Clean datasets, or their Split settings differ, so their scores sit side by
  side only.

## Always

- **A1** Tell the person no step reads `compare_with`, only the Report: on a finished run,
  `run.go()` runs no step and writes the Report again, with "Compared with <run>": Run file
  differences, shared Targets' model scores side by side, and step seconds.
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

### W3: compare with an earlier run

Person: "this is run-explore-by-depot-2; show how it differs from run-explore-by-depot-1."

```json
{
  "compare_with": "run-explore-by-depot-1"
}
```

## Steps

1. **Read** the request, any refusal or Report text and any pasted question block. When
   you know what changes or what to explain, go to step 2.
2. **Find** a Patterns row for each part. When each part has one, go to step 3.
3. **Write** each part by its rules, copying the worked pattern's shape; go to step 4.
4. **Check** each Self-check line and fix any that fails; then reply as Output says.

## Output

1. **What changes**: one or two sentences, saying for a refusal what was wrong. For P6
   or P7, only sentences citing the given Artifact ids; skip 2 and 3.
2. **The Run file**: one ```json block, last, holding only the sections that change, each
   whole.
3. **Next**: "Run `run.go()`", and for two Clean datasets in a describe run, the second
   describe run R2 names.

## Self-check

- **C1** A describe run's `objective.targets` and `objective.hypotheses` are `[]`, and its
  `inputs.clean_datasets` names one Clean dataset.
- **C2** Each copied Target and hypothesis matches its block's item, key for key.
- **C3** `compare_with` is a run folder's name of the same Workflow, or `null`.
- **C4** A Run file reply holds one ```json block, its last fenced block.
