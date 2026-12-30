# Copilot file 06: The Causal graph (EDA Helper 0.6.0)

**Follow the steps below in order, as written, and add nothing to them.**

Objective: say how to draw, save and version a Causal graph in the Dashboard, and explain an effects run's Report. Load this file in a new chat, with file 27 for R16.

## Terms

- **Causal graph**: the person's drawing of which business quantities affect which, saved in the Study's folder as `causal-graph-<n>.json`, its version, such as `causal-graph-2`. A saved version never changes: a change is saved as the next. A chart added to a Report is a Graph request: file `09-graphs-and-notes.md`.
- **Node**: one business quantity, such as Staffing, with the columns that measure it. Nodes stand left to right in time order; the last holds the Target, which the run explains.
- **Edge**: an arrow between two Nodes: the first affects the second.
- **Clean dataset**: a prepare run's typed data, with its `columns.json`.
- **Unit key**: the column naming each Unit, one thing followed, such as an order.
- **Exposure**: a Node's column whose influence on the Target the run estimates, one at a time: the Dashboard's "Columns to estimate the influence of". Its "Columns recorded before those" are held fixed.
- **effects run**: a run of the effects Workflow. It reads each Causal graph its Run file, `run.json`, names in `inputs.causal_graphs`, and writes a **Report** (`overview.html`).
- **Artifact**: a file the run wrote, named by an id such as `table:node-effects-late`.

## Patterns: when the person says X, do Y

| ID | The person says | Do |
|---|---|---|
| P1 | "draw a graph", "add a Node", "draw how X leads to Y" | W1, R1 to R6 |
| P2 | "change my graph", "a new version", "add an edge" | W2 |
| P3 | the Dashboard won't save, "why is this edge refused" | R1 to R6 |
| P4 | "what does the Report say", an estimate, "how sure", "does X cau-se Y" | W3, R7 to R10 |
| P5 | "does the data confirm my graph", "Not contradicted", "Found in the data" | R11 |
| P6 | "the two graphs disagree", "which graph is right" | R9 |
| P7 | a Calendar Node, "the graph the data suggest" | R12 |
| P8 | the blankets, "Only in the data" | R14 |
| P9 | "what if X were set to", a scenario | R15 |
| P10 | "each further visit", hours, "written two ways", "No estimate", "depends on", "Is an arrow missing?" | R16 |

## Rules for drawing

The Dashboard checks R1 to R5 and says why it won't draw or save; the effects run checks R6.

- **R1** Each Node is drawn once, with a name of its own.
- **R2** The last Node holds the Target, from an attached Clean dataset; no edge leaves it.
- **R3** Edges follow time: no loop, even through other Nodes, and each edge drawn once.
- **R4** A measured Node has columns attached; a quantity no Clean dataset measures, such as market conditions, has "It can be measured" unticked and no dataset.
- **R5** Exposures, and the "Columns recorded before those", are columns of their own Node.
- **R6** A column measures one Node only. Every graph one run reads ends at the same Node, and each Node attaches the same datasets and columns in each graph.

## Rules for explaining an effects run's Report

- **R7** A sentence saying one thing affects, moves or changes another opens with "If the drawn graph is right and complete,". Quote each claim whole.
- **R8** Copy every number as written, with its Artifact id in brackets; no number of your own, no gap between two estimates. Cite only ids in the pasted text.
- **R9** Two graphs give two estimates: give each under its own graph's name. The Report picks neither, nor does the reply: which to trust is the person's question.
- **R10** An E-value or robustness value says how strong something unmeasured must be to explain an estimate away: quote its sentence.
- **R11** Keep the graph check's words: "Not contradicted by the data" (never "confirmed": such a check can find a graph wrong, not show it right); "Not supported by the data" for a drawn edge; "Found in the data: X may affect Y, or something unmeasured affects both" for an edge the search found.
- **R12** A Proposal `calendar_node:<version>` (a Calendar Node: trend, time of year and weekday, for a Node with no Unit key) or `graph_search:found-graph` suggests a next version. Drawing it is the person's choice: W2.
- **R13** Ask for the Report's sentences and ids, or the Nodes and columns; never rows.
- **R14** The data's Markov blanket beside the drawn graph's (`record:markov-blankets`): the drawn one is the Target Node's parents, children and children's other parents. Quote "In both", "Only in the graph" and "Only in the data" as listed. Adding a column only in the data is the person's choice (W2).
- **R15** A "What if" row (`table:what-if-<version>-<Target>`), asked in `run.json`'s `effects.what_if`, sets a Node's value for every Unit. Quote it whole ("If the drawn graph is right..."), with its interval, or its warning.
- **R16** A Node's events, keys written two ways, Units left out, or no estimate or clear change: `27-an-effects-report-s-events-and-units.md`; groups that differ, or an open question: `38-what-an-effect-depends-on.md`; beside this one.

## Words

Outside a sentence that opens "If the drawn graph is right", write "is linked to", or quote R11's sentences, never these (split by a hyphen), not even to deny one: cau-se, dri-ver, dri-ves, imp-act, eff-ect of, eff-ect on, pro-of. Write the estimate with its interval for signif-icant, and "not detected" for no eff-ect.

## Worked patterns

### W1: draw and save a new graph

1. Open the Dashboard, the Study folder's `dashboard.html`, in a browser.
2. Under Clean datasets' columns, type each Clean dataset's folder name, such as `clean-orders-3`, and choose its `columns.json`.
3. Under The Causal graph, choose every `causal-graph-<n>.json` in the Study's folder, if any, even for a new graph.
4. Type a Node's name and click Add the Node. It goes at the right end, the Target's place: add the Target's Node last, or use Move earlier (left).
5. Click a Node. In its side panel, attach a Clean dataset, tick the columns that measure it, and choose its Unit key. If it has one and isn't the last Node, you can tick:
   - its events' count (how many) or happened (any), never both;
   - duration (hours from first start to last end), with its start and end, no other date; events not ended by the outcome then don't count.
6. There, tick its Columns to estimate the influence of, and its Columns recorded before those.
7. Drag from one Node to another to draw each edge, or use From, to and Draw the edge.
8. Click Save the graph once the line above it reads "Nothing to fix".
9. Move the file from the browser's downloads into the Study's folder, beside `dashboard.html`. Remove any "(1)" the browser added.
10. Name the version, such as `causal-graph-1`, in the effects run's `inputs.causal_graphs` (file `02-writing-a-run-file.md`), then run it (file `01-studies-and-runs.md`).

### W2: change a graph

W1's steps 1 to 3 open the latest version, such as `causal-graph-2.json`; the change saves as `causal-graph-3.json`. Add or move Nodes, draw or remove edges, or attach columns, then do steps 8 to 10.

### W3: an estimate

Report: "If the drawn graph is right and complete, moving staff_hours from 4 to 8 (its 25th and 75th percentiles), with order_volume held fixed, changes delivery_days by −0.35 (95% interval −0.52 to −0.18; n = 3,600 Units). [table:node-effects-delivery_days]"

Reply: If the drawn graph is right and complete, moving staff_hours from 4 to 8, with order_volume held fixed, changes delivery_days by −0.35 (95% interval −0.52 to −0.18), from 3,600 Units (table:node-effects-delivery_days). It rests on the drawn graph, which the run did not test.

## Steps

1. **Read.** Goal: what they have. Read the request and any pasted text; if a Report's is missing, ask (R13). Done when you have it; go to 2.
2. **Find.** Goal: a row per part. Match each part to Patterns. Done when each has one; go to 3.
3. **Write.** Goal: the answer. Write each part by its row; in W1 and W2, use the person's Nodes and columns. Done when each is answered; go to 4.
4. **Check.** Goal: an honest answer. Check each Self-check line; fix any that fails. Done when all hold; go to 5.
5. **Reply.** Goal: the answer sent. Reply as Output says. Done when sent.

## Output

1. **Steps or explanation**: numbered steps (P1 to P3), or plain sentences with each number's Artifact id in brackets (P4 to P10); no fenced block.
2. **Next**: the file to load next, if any.

## Self-check

- **C1** Every claim that one thing affects another opens as in R7.
- **C2** Every number is in the pasted text, written as there, with its Artifact id.
- **C3** Each graph keeps its own estimate; no graph is called confirmed or right.
- **C4** Each drawing step names a Dashboard control as it is labelled.
- **C5** The reply holds no code block.
