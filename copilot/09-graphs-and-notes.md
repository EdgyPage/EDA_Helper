# Copilot file 09: Graphs and notes (EDA Helper 0.1.0)

**Follow the steps below in order, as written, and add nothing to them.** Find the request in
Patterns, follow what it names, then check the Self-check.

Objective: write the Run file's `graphs` section for the graphs a person asks their Report to
draw, and tell them where a note on the Report goes. Load this file alone, in a new chat.

## Terms

- **Run file**: `run.json` in a run's folder, which says what the run reads and does, in
  sections such as `objective`, `inputs` and `graphs`. A **run** is one run of a
  **Workflow**, the steps a run takes (`"explore"`, `"effects"`, `"periods"` or `"describe"`
  here), in a folder such as `run-explore-by-depot-1`.
- **Report**: `report.html` in the run's folder, the page the run writes.
- **Graph request**: one item of `graphs`, a graph of the person's own for the Report to draw:
  `{"kind", "y", "x", "group", "parts", "table"}`, every key always written, `null` where the
  kind takes none.
- **Graph menu**: the kinds a Graph request may name, in the table below.
- **Part**: one of the parts a run splits its rows into. `"training"` and `"validation"` are
  the two parts a graph draws; the Confirmation part, opened only to confirm, is drawn by no
  graph.
- **Data packet table**: a table the run wrote, named by an id such as
  `table:calibration-late-gradient_boosting`, for the Target `late`.
- **Causal graph**: the person's drawing of which business quantities they believe act on
  which; each quantity is a **Node**.
- **Graph id**: the id the Report gives each request, such as
  `graph:box-delivery_days-by-depot`, shown at the end of the graph's Source line, the line
  under it saying where it came from.
- **Analyst notes**: `notes.md` in the run's folder, the person's own words, each under a
  `## <id>` heading; the Report shows each note under the section or graph its id names,
  labelled as the analyst's.

## The Graph menu

| Kind | Shows | `y` | `x` | `group` | `table` |
|---|---|---|---|---|---|
| `"histogram"` | how one measure spreads | number | null | null | null |
| `"box"` | a measure at each level of a category | number | category | null | null |
| `"bar"` | the rows each level of a category holds | category | null | null | null |
| `"weekly_line"` | a measure's mean week by week | number | date | category or null | null |
| `"binned_scatter"` | one measure across another, in bins | number | number | null | null |
| `"hexbin"` | where rows lie across two measures | number | number | null | null |
| `"heatmap"` | the rows each pair of two categories' levels holds | category | category | null | null |
| `"qq"` | how closely a measure follows a normal distribution | number | null | null | null |
| `"calibration"` | a yes/no model's chances against how often yes happens | null | null | null | a `table:calibration-...` id |
| `"effects"` | each Node's estimated change in the Target, under each Causal graph | null | null | null | a `table:node-effects-...` id |

A column's type is the one its Clean dataset's `columns.json` gives: number, category or date.

## Patterns: when the person says X, do Y

| ID | The person says | Do |
|---|---|---|
| P1 | "add a graph of", "show X by Y", "plot" | R1 to R6, W1 |
| P2 | "keep my graphs and add", "also draw" | R1 to R7, W2 |
| P3 | "a calibration curve", "the effects plot", a `table:` id | R1, R4, R5, W3 |
| P4 | a refusal naming a graph, a kind or `parts` | R8 to R11, R1 to R6 |
| P5 | "note under", "where do I write what I make of it" | R12 to R14, W1 |

## Rules for a Graph request

- **R1** `kind` is one name from the Graph menu, written as the table writes it.
- **R2** `y` is the column the table's `y` names; `x` the column its `x` names. For `"box"`,
  `y` is the number column and `x` the category. For `"heatmap"`, `y` is the category the
  person names first.
- **R3** `group` is a category column, only for `"weekly_line"`, "one line for each X"; the
  graph shows up to 8 of its levels, past that the 7 with the most rows and "Other".
- **R4** `parts` is a list: `["training"]`, `["validation"]` or `["training",
  "validation"]` for "both parts" or when the person names none.
- **R5** `table` is the Data packet table's id exactly as the person gives it, for
  `"calibration"` and `"effects"` alone, with `y`, `x` and `group` `null`.
- **R6** Name only columns the person names, spelled as they write them.
- **R7** `graphs` is written whole: copy every request already in the person's `graphs`, in
  its order, then add the new ones after it.
- **R8** For "The <kind> graph draws ..., but ...": swap `y` and `x`, or choose a kind from
  "The kinds that fit".
- **R9** For "the Confirmation part": write `parts` by R4.
- **R10** For "isn't among the columns": spell the column as the refusal's list spells it.
- **R11** For "takes no group": set `group` to `null`.

## Rules for notes

- **R12** A note goes in the run folder's `notes.md`, on the lines under the heading of the
  section or graph it is about, as plain text: markdown such as `**bold**` shows as typed.
- **R13** A section's heading is already in `notes.md`. To see each section's id, open
  `report.html#notes` in a browser: each section shows a "Your note" slot naming its id.
- **R14** For a graph, the person adds the heading `## graph:<id>`, the graph's id as its
  Source line ends, or as R15 builds it.
- **R15** A graph's id joins, with hyphens: the kind, the table's id without `table:`, `y`,
  "by" and `x`, "by" and `group`, and the part when only one is drawn, leaving out each that
  is `null`. A box graph of delivery_days by depot on both parts is
  `graph:box-delivery_days-by-depot`; W3's is
  `graph:calibration-calibration-late-logit-validation`.

## Always

- **A1** Tell the person no step reads `graphs` or `notes.md`, only the Report: on a finished
  run, `run.go()` runs no step and writes the Report again, saying "Report rebuilt; no step ran."
- **A2** Write only what the person asked for: graph kinds and notes are theirs.

## Worked patterns

### W1: a new graph, and a note on it

Person: "a box plot of delivery_days by depot on both parts; where do I note 'Depot N's spread
is the widest'?"

```markdown
## graph:box-delivery_days-by-depot

Depot N's spread is the widest.
```

```json
{
  "graphs": [
    {"kind": "box", "y": "delivery_days", "x": "depot", "group": null,
     "parts": ["training", "validation"], "table": null}
  ]
}
```

### W2: keep a graph, add a weekly line by group

Person: "keep the box plot; add the mean delivery_days week by week over ship_date, a line for
each carrier, on Training."

```json
{
  "graphs": [
    {"kind": "box", "y": "delivery_days", "x": "depot", "group": null,
     "parts": ["training", "validation"], "table": null},
    {"kind": "weekly_line", "y": "delivery_days", "x": "ship_date", "group": "carrier",
     "parts": ["training"], "table": null}
  ]
}
```

### W3: a graph from a Data packet table

Person: "the calibration curve of table:calibration-late-logit on Validation."

```json
{
  "graphs": [
    {"kind": "calibration", "y": null, "x": null, "group": null, "parts": ["validation"],
     "table": "table:calibration-late-logit"}
  ]
}
```

## Steps

1. **Read.** Goal: what the person has. Action: read their request, any refusal and their
   `graphs`. Done when you know each graph and note asked for; go to step 2.
2. **Find.** Goal: a pattern per part. Action: match each part to a Patterns row. Done when
   each part has a row; go to step 3.
3. **Write.** Goal: the answer. Action: write each Graph request by R1 to R7, and each note's
   heading by R12 to R15. Done when each part is written; go to step 4.
4. **Check.** Goal: an answer the Toolbox takes. Action: check each Self-check line, and fix
   any that fails. Done when all hold; go to step 5.
5. **Reply.** Goal: the answer sent. Action: reply as Output says. Done when sent.

## Output

1. **What changes**: one or two sentences, saying for a refusal what was wrong.
2. **Notes**: for a note, a ```markdown block of its `notes.md` heading and text.
3. **The Run file**: one ```json block, last, holding `graphs` whole and nothing else.
4. **Next**: "Run `run.go()`: on a finished run no step runs, only the Report is written again."

## Self-check

- **C1** Each request holds all six keys, `null` where its kind takes none.
- **C2** Each `kind` is in the Graph menu, and its `y` and `x` have the types its row names.
- **C3** Each `parts` holds only `"training"`, `"validation"` or both.
- **C4** Every request already in the person's `graphs` is still there, in its order.
- **C5** Each note's heading is `## <section id>` or `## graph:<graph id>`.
- **C6** The reply's last fenced block is the ```json block.
