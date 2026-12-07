# Beginner reader: ticket 45, Copilot file 00 and the pointers

Read on the newest Opus (`.claude/agents/beginner-reader.md`) before the commit. Saved as the
reader wrote it, except that the worktree's absolute path is written relative to the repo.

Beginner reader on ticket 45 (worktree `.claude/worktrees/b45`, `git diff 83d0aa8`)

Scope: the only user-facing text this diff changes is in the Copilot files (`copilot/00` to `07`). No docstring, printout, refusal, Report sentence or Statistics guide entry changed, so I read those Copilot files. To check what they point to, I also read `copilot/08`, `09` and `11`, `eda_helper/run.py`, `report.py` and `report_prepare.py`. `docs/copilot-eval.md` and `tools/` don't ship to users, so I only skimmed them. All paths below are under `.claude/worktrees/b45/copilot/`.

## Stops

### 00-start-here.md
1. **L11 and L55.** "one of the twelve files in this folder"; "`10-a-run-s-models-afterwards.md`: a run's model after the run". I expected to find twelve files. The folder holds eleven, and file 10 is missing (ticket 46 writes it). P10 (L73) and R12 (L95) send me to a file that doesn't exist. **Reread, then checked the folder.** Stuck if this is exported before 46.
2. **L28-29.** "A **Warning**, a line `Warning: ...`, stops nothing: the run goes on as written." I already knew "warning" as a Proposal's warning that needs a reason: 01 L33 "carries no warning", 04 "A warning, so its Decision needs your reason", 07 R3. Reports also print bold "Warning:" lines: under a Proposal (`eda_helper/report.py:527`) and for kept duplicates (`eda_helper/report_prepare.py:719`). So P7's "a `Warning:` line" (L70) also matches Report text, which belongs in 05. I looked in `CONTEXT.md` (a stop): it has no Warning entry. **Reread.**
3. **L70-71.** P7 "a `Warning:` line" goes to 07; P8 "a `Warning: suite...` line" goes to 08. A suite warning fits both. Step 2 says "apply the Rules, R1 first", but R1 covers only refusals and Python errors. R10 says "Choosing or narrowing models", which a warning is not. No rule breaks the tie. **Stuck.**
4. **L78.** "R1 A refusal or a Python error pasted from a cell: 07, whatever it names." Yet 08 has "Rules for warnings and refusals" and a P12 for a `suite.only` refusal, 09 P4 handles "a refusal naming a graph", and 11 P2/P5 handle describe and `compare_with` refusals. I couldn't tell whether to load 07 or the file that teaches that refusal. **Reread, then guessed 07.**
5. **L89-100.** R8 is followed by R10. R9 sits further down, under "What to give Copilot". **A moment**, looking for the missing R9.
6. **L68 and L71.** P5 "how long the run took, the Run summary" goes to 05; P8 "too slow" goes to 08. "My run was too slow, how long did step 5 take?" fits both, and no rule decides. **A moment.**
7. **L86 vs L96.** R6 "Any other Report: 05"; R13 "A run with no Target, or comparing two runs: 11". So which file explains a describe run's Report? 05's Objective (05 L6) names only prepare, explore and periods. **Reread.**
8. **L30-31.** "Take-away Dashboard: a run's own Dashboard, one page in its folder, to edit the run on another computer." Why another computer, when the Study already has `dashboard.html`? The reason ("a computer whose browser runs scripts") is only in `eda_helper/run.py`'s module docstring. I looked it up in `CONTEXT.md` (a stop). **A moment.**
9. **L32-33.** "with the Targets each fits, when it runs and what it costs". Does "the Targets each fits" mean kinds of Target (number or category)? Is the cost time, memory or money? **A moment.**
10. **L36.** "one graph a person asks a run's Report for, from the Graph menu". Where is the Graph menu: the Dashboard or the Report? Only 09 L19 says. I looked it up in `CONTEXT.md` (a stop). **A moment.**
11. **L72.** P9 "write a note", `notes.md`, goes to 09. But Run files have `notes` keys too (02 R12 under `effects`; 07 W2 `"notes": ""` under `columns`). Does "a note in my Run file" go to 02 or 09? **A moment.**

### 01-studies-and-runs.md
12. **L34-35.** "`run.model(target, model, predictors="full")`: loads a model the run fitted (file `10-a-run-s-models-afterwards.md`)". I wanted to know what `predictors` can be besides "full" and what the call returns. The pointer goes to the missing file. Then `eda_helper/run.py` `Run.model` turned out to refuse: "Loading a run's fitted model isn't built yet in this version of the Toolbox." So a cell written from 01 (A1 L99 allows it) is refused. **Stuck.**
13. **L61 and L93-95.** P9 "on another computer" points to R11: "with its Run file and no data row ... the person carries it there, saves `run.edit.json` from it, brings that back". I read "no data row" twice. I couldn't tell how it gets carried there, or why `dashboard.html` won't do. **Reread.**
14. **L66.** "Its first cell starts `import eda_helper as eh`, before numpy or pandas." The reason (capping numpy's threads) was cut, so the order looks arbitrary. Does it matter if pandas is already imported? **A moment.**
15. **L42, L37/L59, L46, L47.** "`cleaning/`: Cleaning scripts", "Statistics guide", `report.html`. Their Terms were removed, and "from `orders.zip`" appears while the Raw data Term no longer mentions zips. **A moment.**

### 04-answering-proposals.md
16. **L89-90.** "R6 A stale Decision no longer counts ... the Dashboard marks it "Asked again"." The action ("Answer it again, as a new one") was cut, so the rule states a fact and gives no instruction. **A moment.**

### 05-reading-a-report.md
17. **L13-14.** "Each claim's **Citation chips** show its ids, pasted often in brackets." I had to reread the grammar. Also, the pasted Report uses square brackets (W1 `[table:...]`), but R2 asks for round ones `(table:types-form)`. **Reread.**
18. **L28 and L99-100.** The Term says "times, memory peak and work". R12 says "Its operations are a rough count, not measured. It says nothing about the data." I wasn't sure "work" and "operations" meant the same thing. And the table shows "Rows × columns", which is about the data. **Reread.**
19. **L162.** "C3 No word from the Words table's left column appears." "in any form" was dropped. Do "significantly" or "proved" count now? **A moment.**
20. **L92-94.** R9 now ends "A new graph or a note: file `09-graphs-and-notes.md`." Because it is tacked onto the effects-run rule, it reads as if it applied to effects Reports only. **A moment.**

### 06-the-causal-graph.md
21. **L14-15.** "A chart in a Report is a Graph request instead". The Report has its own charts (Distributions and others), which are not Graph requests, and 00 R11 sends "a graph already in the Report" to 05. **Reread.**

### 07-fixing-a-refusal.md
22. **L6.** "from a message that stopped a notebook cell". The title is still "Fixing a refusal", but step 2 now handles warnings, which stop nothing. **A moment.**
23. **L48 vs L84.** R3 says "A warning needs `reason="..."` in the person's words." R13 says "A warning needs no fix". Same word, two different things, opposite instructions in one file. **Reread twice.**
24. **L132-134.** "for a warning, go to step 5". Step 5's goal is "a fix the Toolbox takes", and C1 says "The fix does what the message's last sentence says". Output 3 (L150-152) says "then `run.go()`". It's unclear which of these apply when a warning got no fix. **Reread.**
25. **L84-85.** "A change the person asks for is written as R4 says; file `08-choosing-models.md` teaches `suite`, `09-graphs-and-notes.md` `graphs`." The verb is left out. `graphs` is not in the Run file Term (L18), and R4 copies "each section the message names". **Reread.**
26. **L118.** "### W4" follows W2; W3 is gone, and P3 (L32) now names no worked pattern. **A moment.**
27. **L23.** "**Dashboard**: `dashboard.html`, a page that edits a Run file". Now that a take-away `dashboard-<run folder>.html` exists, which one does R10's "open `run.json` in the Dashboard again" mean? **A moment.**
28. **L161.** "C6 A warning got a fix only for a change asked for (R13)." **Reread** to parse it.

`CONTEXT.md` lookups, counted as stops: Warning (no entry), Take-away Dashboard, Graph request, Run summary.

## Sentences claiming more than they show
No Report or Statistics guide sentence changed. In the Copilot text:
- **00 L34-35:** "**Model card**: the written record of one fitted model, so it can be rebuilt and used on new data after the run." Also **01 L34:** "loads a model the run fitted". Both promise something `Run.model` doesn't do in this version: it refuses.
- **05 L100:** "It says nothing about the data." This is absolute, but the Run summary table shows each step's rows × columns.

## The three costliest stops
1. **Routing a warning or refusal (stops 3 and 4).** 00 P7 and P8 tie on a `Warning: suite...` line and no rule breaks the tie. R1 sends every refusal to 07 even though 08, 09 and 11 teach their own.
2. **`run.model` in 01 L34-35 (stops 12 and 1).** It points to file 10, which is missing, and the Toolbox refuses the call in this version.
3. **"warning" means two things (stops 2 and 23).** In 07, R3's Proposal warning needs a reason while R13's `Warning:` line needs no fix, and Reports print "Warning:" lines that 00's P7 would wrongly send to 07.
