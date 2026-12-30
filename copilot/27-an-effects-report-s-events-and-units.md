# Copilot file 27: An effects Report's events and Units (EDA Helper 0.6.0)

**Follow the steps below in order, as written, and add nothing to them.** Explain only the pasted Report, in its words and numbers.

Objective: explain what an effects run's Report (`overview.html`) says of a Node's events, the Units it left out and an estimate it didn't make. Load this file with `06-the-causal-graph.md`, in a new chat: 06 has the rules for every claim and for drawing the graph; this one reads the parts below.

## Terms

- **Artifact**: a file the run wrote, with an id such as `table:node-effects-late`; the Report cites it in brackets.
- **Run file**: `run.json` in the run's folder, with its settings, such as `effects`.
- **Cleaning script**: a short Python file the person writes to fix Raw data before a prepare run reads it.
- **Causal graph**: the person's drawing of which business quantities affect which, such as `causal-graph-1`. A **Node** is one quantity in it; the last Node holds the **Target**, the column the run explains.
- **Unit**: one thing followed, such as an order. Its **Unit key** is the column naming it, which joins the Nodes' datasets.
- **Event** or **visit**: one row of a Unit at a Node, such as one inspection.
- **Exposure**: the column whose influence on the Target an estimate gives.
- **Segment**: a group of Units, such as the reworked ones.
- **Outcome time**: when a Unit's Target value was recorded: the Run file's `effects.outcome_time_column`, else the date that prepare split the Target's dataset on, which the person checks. With neither, the run refuses a dataset that has times, unless the Run file's `links` says that its values never change.

## Patterns: when the person says X, do Y

| ID | The person says | Do |
|---|---|---|
| P1 | "each further visit", "having been to", "each further hour" | W1, R1 to R3 |
| P2 | "written two ways", Units missing at the last Node | R4 |
| P3 | "no time", "where did my Units go" | R5, R6 |
| P4 | "only dates", the order within the day, a warning on shared data such as staffing | R7 |
| P5 | "No estimate for", "within" a Segment | W2, R8 |
| P6 | "shows no clear change", "can I say it helps" | R9 |
| P7 | "no row with that", "known too late", a dataset linked by site and day | R12 |
| P8 | "shared rows" | R13 |

## Rules for a Node's events

- **R1** A count, "each further visit to Inspection": one step for every visit, the first and later ones alike. Only visits known before the outcome count: one at the outcome's very time doesn't, and one that shares its day does where either has only a date (R7). A visit counts as known by the column the Report names, which can be later than when it happened: say "wasn't known before the outcome", never "came after it". If the Node also names its hours, its events that hadn't ended by the outcome are left out. All the Node's estimates read the same events, so naming the hours can change the count and whether any happened too.
- **R2** Whether any happened, "having been to Audit": Units that had been there against those that hadn't.
- **R3** Hours, "each further hour from first start to last end at Picking": the time between visits counts too. A Unit never at the Node has no hours, so every estimate that uses the hours leaves it out: quote how many.

## Rules for what is left out

- **R4** Keys "written two ways", such as A-01 and a-1: the run never joins them, so one Unit counts as two. If they are the same Units, make the keys alike in a Cleaning script (file `03-a-cleaning-script.md`), prepare that dataset again, then run effects with the new version.
- **R5** An event with no time is left out, since nothing shows that it was known before the outcome. The Unit's count, or whether any happened, is then unknown, not 0 or no, so estimates that use it leave the Unit out.
- **R6** A Unit whose outcome has no time is left out of every estimate: its row says that it reached the end, but not when. If the blank means that the Unit hadn't got there yet, that row shouldn't be there. The person takes it out of that dataset, and the run then follows the Unit as one that hadn't reached the end.
- **R7** Data with no Unit key, such as staffing by day: a Unit's day is the day it was first at the Node that the graph's edge points to, such as Picking. It takes that day's last row known before its outcome or the end of its follow-up days, whichever comes first. Follow-up days (`effects.follow_up_days`) are how many days after a Unit starts its outcome is counted. So an order first picked on 3 May, with its outcome at 14:00 that day, takes the last staffing row of 3 May known before 14:00. A Unit with no such row has no value, so an estimate can rest on fewer Units. **"There are only dates in"**, for any Node: its row of the outcome's own day is read, and the date alone doesn't show that it was known first. If it wasn't, the estimate may be wrong in size or direction. Quote how many Units rest on such a row. To be surer, name a column that holds times of day, as the dataset's `known_at` in `links`, or as the outcome time. For a dataset read by day only, `effects.keyless_lag_days` at 1 asks about the day before instead. For one linked by a day column, link it by an earlier day (file `31-linking-datasets.md`).

## Rules for an estimate

- **R8** "No estimate for" an Exposure within a Segment: the drawn graph says that the Exposure may change which Units are in the Segment, so comparing inside it could mislead. Say that any other table split the same way can have the same fault, comparing inside groups that the Exposure may change, and point to the estimate for every Unit. Under a graph the search found, no Segment has an estimate.
- **R9** "shows no clear change" means that the interval holds 0: the data fit a rise, a fall or no change. Keep those words, with the estimate and its interval; never write "changes".
- **R10** Open each claim that one thing changes another with "If the drawn graph is right and complete,". Outside such a sentence, write "is linked to".
- **R11** Quote only pasted numbers, each with its pasted Artifact id in brackets; never compute one. Ask for the Report's sentences and ids; never rows of data.
- **R12** The Run file's `links` can name keys for a dataset, such as site and day. Each Unit then reads the row last known before its outcome with its own keys. Quote the count of each reason for no value: "no row with that site and day at all" (check how the keys are written in both), "only rows known too late" and "only rows with no time".
- **R13** "n = 600 Units on 12 shared rows of clean-sites-1" means that many Units read each row, so the estimate rests on the 12 rows, not on the 600 Units: say so.

## Worked patterns

### W1: each further visit, some Units left out

Report: "If the drawn graph is right and complete, each further visit to Repair, with age held fixed, changes days_open by 1.4 (95% interval 1.1 to 1.7; n = 804 Units). [table:node-effects-days_open] 12 Repair events have no time in started_at, so they are left out. [record:graphs-read]"

Reply: If the drawn graph is right and complete, each further visit to Repair, with age held fixed, changes days_open by 1.4 (95% interval 1.1 to 1.7), from 804 Units (table:node-effects-days_open). The model gives every visit the same step. 12 Repair events have no time, so the run left them out (record:graphs-read).

### W2: no estimate within a Segment

Report: "No estimate for speed at press (within recoated): speed comes before recoated in the drawn graph, causal-graph-2, and may change it. [table:node-effects-scratches]"

Reply: In the drawn graph, causal-graph-2, speed comes before recoated and may change which parts are recoated, so the run makes no estimate there (table:node-effects-scratches). Any other table split by recoated can have the same fault. Read the estimate for every Unit instead.

## Steps

1. **Read.** Goal: the Report's text. Read what was pasted; if none, ask (R11). Done when you have it; go to 2.
2. **Find.** Goal: a pattern per part. Match each part to a Patterns row. Done when each has one; go to 3.
3. **Write.** Goal: the explanation. Write each part by its row. Done when each is answered; go to 4.
4. **Check.** Goal: an honest explanation. Check each Self-check line; fix any that fails. Done when all hold; go to 5.
5. **Reply.** Goal: the answer sent. Reply as Output says. Done when sent.

## Output

1. **Explanation**: two to six plain sentences, each number with its Artifact id; no block.
2. **Next**: what the person can do, and the file to load for it, if any.

## Self-check

- **C1** Each claim that one thing changes another opens as R10 says.
- **C2** Every number is in the pasted text, with its Artifact id.
- **C3** Each group of Units left out has its count and its reason.
- **C4** An interval holding 0 is given as "shows no clear change".
