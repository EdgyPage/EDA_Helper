# The Copilot files for 0.2

Type: grilling
Status: resolved
Release: 0.2
Blocked by: 18

## Question

What must the Copilot files (`copilot/`) teach for 0.2, and does the Copilot evaluation's task
list grow? Round 3 fixed the forms Copilot will write or read: `suite.only` and
`suite.settings` (tickets 10, 11), the `graphs` section (15), `suite.search` and `suite.pin`
(23), `notes.md` (17), `run.model(...)` and `predict` (20), the Run summary (05), the `describe` Workflow (46) and the
Dashboard to take away (42). Settle which file teaches each (a new file, or a section of an
existing one, each under 9,000 characters), which rule ids they get, and which new evaluation
tasks measure them (`tools/copilot_eval.py`, `docs/copilot-eval.md`).

## Answer

Resolved 2026-12-05 by grilling (round 5, `.scratch/eda-helper-v0.2/round-5.md`, Q1 to Q4): the user answered "all as you said", so every recommendation is the decision.

### Q1 - Which file teaches what

Add four new files, each under 9,000 characters, and short pointers in the old ones:

| New file | Teaches |
|---|---|
| `08-choosing-models.md` | `suite.only` (names or `"best"`), `suite.settings` and their warnings, `suite.search` and `suite.pin` (0.3), `columns.fills`, reading the Model library page |
| `09-graphs-and-notes.md` | the `graphs` section, the Graph menu's kinds, `notes.md` and `report.html#notes` |
| `10-a-run-s-models-afterwards.md` | `run.model(...)`, `predict(path)`, `card`, the prediction table's columns, reading a Model card |
| `11-describe-and-comparing-runs.md` | the `describe` Workflow's Run file and Report, "Questions worth asking", `compare_with` |

The Run summary goes in 05, the take-away packet in 01, and 00's Terms gain the new words. Each
old file is trimmed to make room for its one-line pointer.

### Q2 - Index and rule ids

00 is rewritten for 0.2.0: "the twelve files"; new index lines P8 to P11, one per new file; new
rules continuing from R10:
- **R10:** choosing or narrowing models, or a model's settings: 08. Writing any other Run file
  section: 02.
- **R11:** asking for a graph, or writing a note: 09. Explaining a graph already in the Report: 05.
- **R12:** using a model after the run, or a prediction file: 10.
- **R13:** a run with no Target, or comparing two runs: 11.

Ids already given never change meaning.

### Q3 - The evaluation's new tasks

6 tasks per new file (24 in all, 83 in total), each file's TOML written before the file is tuned:
- 3 `held_out` and 3 `dev`;
- kinds: `run_file_edit` for 08, 09 and 11; `notebook_code` for 10; one `report_explanation` each
  for 05's Run summary and 10's Model card;
- 3 new `routing` tasks in 00's set, one for each of R10 to R13 but R12, whose routing is already
  plain.

The export's rule holds unchanged: arm C's held-out pass rate must not fall.

### Q4 - "Don't refuse ever" and file 07

07 keeps its name and job, "Fixing a refusal", and gains a short "A warning in the run's output"
step. A warning needs no fix; the person reads it, and where it names a setting, may change it.
Refusals left in 0.2 are only unknown names and wrong types, so 07's examples are cut to those
plus the data refusals that stay. Its tasks are rewritten to match.
