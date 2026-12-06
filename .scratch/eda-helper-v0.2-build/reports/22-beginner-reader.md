Beginner-reader report for ticket 22 (the take-away Dashboard), worktree `.claude/worktrees/b22`, diff against e877db0.

(Saved verbatim, with each absolute path written relative to the repo.)

What I read: the changed public docstrings (Study.new_run, Run.apply_edit), the refusals and helpers in run_file.py, the new page text in dashboard.py (and the static page text a take-away still shows), and the printouts. To see the printouts I ran new_run on example_study plus a set of apply_edit cases in a scratch Study under <scratchpad>/b22: a graph-only edit, the same graph twice, a graph plus a Run file change, an edit that changes nothing, a looped graph, a changed base, and two badly shaped edits. I edited nothing in the repo.

## Stops

1. eda_helper/study.py:108 (new_run printout): "in the Dashboard (open …\dashboard.html in a browser, or carry the run's own, …\dashboard-run-explore-first-look-1.html, to a computer whose browser runs scripts) or in a text editor."
   - What I expected: one way to open the Dashboard.
   - What confused me: "the run's own," leaves out its noun ("own Dashboard"). "To a computer whose browser runs scripts" hints that this computer's browser might not run scripts, but nothing says so or how I would know. The sentence holds three full paths inside a parenthesis.
   - Cost: a reread, then a guess about why I would carry it anywhere.

2. eda_helper/dashboard.py:468-470, 477-479, 487-488, 548-551, 532-538 and 588-589 (static page text that every take-away still shows), read beside the new take-away message at dashboard.py:4267.
   - The take-away has already opened run.json, the Clean datasets and the graphs. The page still says:
     - "Choose run.json in the run's folder … in this Study's folder"
     - "name the folder here to open each Proposal's Artifacts"
     - "name its folder, then choose the columns.json in it"
     - "Choose every causal-graph-<n>.json in the Study's folder … Choose none only when the Study has no Causal graph yet"
     - "open run.json here again and redo the edit"
     - "The version to save as … The number n of causal-graph-n: after the latest you opened, so no version is written over."
   - What I expected: the take-away page tells me what to do away from the Study.
   - What confused me: it tells me to pick files I don't have on the other computer. It also asks for a version number that the take-away ignores, because apply_edit numbers each graph itself. The take-away message comes after the "Choose run.json" intro and the picker, not before them.
   - Cost: stuck. I could not tell which instructions apply here.

3. eda_helper/dashboard.py:4173-4177: "Kept this graph for run.edit.json, with any you kept before: save the edit under Save the edit, and run.apply_edit writes each into the Study as its next version, and says which. To use one in an effects run, name that version under Inputs, in Causal graphs."
   - What confused me: "name that version", but I don't know the version until apply_edit prints it. The page then raises its own version box (line 4189) to a number that may not be the one the Study gives. "Save the edit under Save the edit" reads as a typo until I find the heading at :525.
   - Cost: a reread.

4. eda_helper/run.py:962-964 (printout): "It writes 1 Causal graph drawn in the Dashboard into the Study, each as its next version:"
   - What confused me: "each" for one graph, and "its" (the graph's? the Study's?).
   - Cost: a moment.

5. eda_helper/run.py:967-969 (printout): "It leaves out 1 Causal graph the Study holds already, as causal-graph-1: a graph is written once."
   - What confused me: "as causal-graph-1" means "held as". I first read it as "left out as causal-graph-1". When an edit only brings graphs the Study already holds, nothing more is printed, neither "Applied" nor "nothing applied", so I wasn't sure whether it had finished.
   - Cost: a reread.

6. eda_helper/run.py:992-994 (refusal): "run.edit.json holds a Causal graph the Toolbox can't write, so nothing of it is applied: causal-graph-3 has an edge from "B", its last Node, to "A". … Draw it again in the Dashboard, and save the edit again."
   - What confused me: "causal-graph-3" is a version that exists nowhere. It is the number apply_edit would have given the graph, and not the one the page showed me. With two kept graphs I can't tell which one is meant. Run on a new Study, the first refusal I saw named "causal-graph-1" while the Study held no graph.
   - Cost: stuck on which graph to redraw.

7. eda_helper/run_file.py:349-353 (changed-base refusal): "…applying run.edit.json to the run run-explore-first-look-1 could undo that change. Make the edit again from run-explore-first-look-1's run.json as it is now: open it in the Dashboard, or open the run's own Dashboard in its folder, which the run writes again each time its Run file changes."
   - What confused me: "the run run-…" stutters. I was away with the take-away, and this sends me back to the run's folder, so I have to carry the page again. That is implied, not said.
   - Cost: a reread.

8. eda_helper/dashboard.py:2535-2536: "Each Artifact opens from packet/ beside this page, where the run's folder is carried with it."
   - What I expected: the take-away is one file with nothing else needed.
   - What confused me: "where" reads as a place, though it means "if you carried the run's folder too". The "run's folder" box (:476-481) still shows, with help text that no longer applies.
   - Cost: a reread.

9. eda_helper/dashboard.py:4267-4271: "This is the run's own Dashboard, written by the run with its Run file, its Clean datasets' columns, the Study's Causal graphs and its Run plan's counts inside … carry run.edit.json back, and apply it with run.apply_edit."
   - What confused me: "its Clean datasets'". The run's? It embeds every Clean dataset of the Study (run.py:_take_away_inputs_of). "Back" to where: the Study's computer?
   - Cost: a moment.

10. eda_helper/run.py:212-213: "Applied. To use a Causal graph in an effects run, name its version under Inputs, in Causal graphs."
    - What confused me: "Inputs, in Causal graphs" is the Dashboard's labels. In a text editor or the notebook I would look for inputs.causal_graphs. When the edit also changes the Run file, this hint is not printed at all.
    - Cost: a moment.

11. Glossary: CONTEXT.md:72 defines "Take-away Dashboard", but no text a user sees uses that word. They all say "the run's own Dashboard". I found it only by searching for "own Dashboard".
    - Cost: a moment (one CONTEXT.md stop).

## Sentences that claim more than holds

- eda_helper/study.py:79-80: "the run writes it again each time its Run file changes."
- eda_helper/run_file.py:352-353: "the run's own Dashboard in its folder, which the run writes again each time its Run file changes."
- eda_helper/run.py:52-53 and :887: "so it always matches the Run file".

Why these don't hold: only new_run, go and apply_edit call write_take_away (run.py:214, 360; study.py:104). Run.decide (run.py:254), Run.accept_all (run.py:290) and a hand edit in a text editor all change run.json without rewriting the page. If I decide, then carry the page off and edit, the edit's base hash is out of date and the edit will be refused as changed.

- eda_helper/dashboard.py:4270: "It holds no row of the data." This is held by the Raw-value test, so I flag it only as a certainty worded more broadly than the check behind it.

I found no "significant" or causal claims in what this diff changes.

## The three costliest stops

1. Stop 2: the take-away page keeps the plain Dashboard's instructions (pick run.json, columns.json and the graph files, name the run's folder, choose a version number), and they contradict how it works away from the Study.
2. Stop 6: a refused graph is named by a version that exists nowhere, so I can't tell which drawing to fix.
3. Stops 7 and 9 to 11 together, under the false "writes it again each time its Run file changes": after decide or accept_all the page I carry is out of date, nothing warns me, and the refusal that follows tells me to trust the same promise.
