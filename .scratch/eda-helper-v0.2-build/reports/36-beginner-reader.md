Beginner-reader report for ticket 36 (Graph requests), worktree .claude/worktrees/b36, diff against f2a63db.

What I read: the changed docstrings in `eda_helper/graph_menu.py` (module docstring, `request_of`, `columns_of`), `eda_helper/report.py` (module docstring's new bullet, `RequestedGraphs`, the section text) and `eda_helper/run.py` (`Run.go`), and the printed line from `_go`. To see what a person actually sees, I built the section with the ticket's own test helpers, writing only into <scratchpad>/b36/ (scripts `render.py` and `render2.py`). I rendered five cases: two requests, the 5 MB fallback with the limit lowered, 52 requests, a Derived set column on Validation only, and three refusals. The ticket changes no Statistics guide entry and no Copilot or README text. I used CONTEXT.md once (Source line, Graph request), which counts as a stop and is listed below.

## Stops

1. eda_helper/records.py:396 `left_out = "none left out"` and charts_distributions.py:1514 `"No row was left out."`, as they appear on a requested graph. Rendered Source line: "Source: explore-1; data: clean-orders-3, periods-weekly-1; columns: minutes, period; drawn from 200 rows; none left out; drawn for your Graph request; Artifact graph:box-minutes-by-period-validation." That dataset has 800 rows.
   - Expected: CONTEXT.md:316-318 says a Source line names "the rows drawn and left out", so I expected "Validation rows only; 600 left out (Training and Confirmation)".
   - Confusion: the line never says which part was drawn. The only clue is the "-validation" ending of the id. Even with both parts, 200 Confirmation rows are silently gone and the line still says "none left out". I had to work out 200 against 800 myself.
   - Cost: stuck. I had to look up the glossary, and I still can't trust n.

2. eda_helper/report.py:864-865, the refusal when a request names a table no step wrote. Rendered: "The Graph request graph:calibration-nothing-a-by-b draws from table:nothing, but this run wrote no such table. Its tables are: graph:minutes, graph:site, table:minutes-by-site, table:run-summary and table:confirmation-openings."
   - Expected: a list of tables I can put in `table`.
   - Confusion: it offers `graph:minutes` and `graph:site`. The Run file check refuses those, because rules.json:427 `graph_table` needs an id starting "table:". It also offers table:run-summary and table:confirmation-openings, which aren't things you'd draw.
   - Cost: a reread, then a guess. I'd try `"table": "graph:minutes"` and get refused.

3. rules.json:431 `past_most_graphs`: "graphs: {count} Graph requests, past the {most} a Report draws; the run draws the first {most} and lists the rest by name.", against report.py:856 "A Report draws only the first 50 Graph requests."
   - Confusion 1: the warning counts every item including duplicates (`len(graphs)`, run_file.py:636). The Report counts after dropping duplicates (report.py:784 `ordered[:MOST_GRAPHS]`). So 51 items with one duplicate prints the past-50 warning, but the Report draws all 50 and lists none.
   - Confusion 2: the warning says "by name", but the Report lists by Artifact id.
   - Cost: stuck until I read both functions.

4. eda_helper/report.py:890, the notice: "11 of 20 graphs are shown as links, to keep this page under 5 MiB. Each is drawn in full in its file in the Data packet folder, packet/."
   - "MiB" read as a typo for MB for a moment. The ticket's spec says "5 MB".
   - The notice comes before the section's opening sentence ("The graphs this run's Graph requests ask for..."), so I read "shown as links" before knowing what the section is.
   - Cost: a moment.

5. eda_helper/run.py:363 `print("Report rebuilt; no step ran.")`. It prints after `_write_report`'s own line (run.py:838): "The run is done. Its Report is <path>: open it in a browser."
   - Confusion: on a rebuild I read "The run is done" first, then learn nothing ran. I expected the rebuilt line before the Report's path, or the two as one line.
   - Cost: a moment.

6. eda_helper/graph_menu.py:90-92: "The Run file's `graphs` item `item`, already checked as one, as a Graph request with its Artifact id ... the kind, then the run table without its `table:`, `y`, `x` (after "by"), the group (after "by") and the one part drawn, where only one is".
   - "already checked as one": one what? I guessed "already passed the Run file check as a Graph request".
   - The list of id pieces mixes backticked keys, a prose aside and two "(after "by")". I rebuilt `graph:box-delivery_days-by-site` by hand to follow it.
   - Cost: a reread, twice.

7. The id of a table request, as rendered: `graph:calibration-calibration-late-ols-actual_share-by-predicted_share`.
   - "calibration-calibration" looked like a bug until I worked out that it is the kind followed by the table id with `table:` removed.
   - Cost: a moment.

8. eda_helper/graph_menu.py:126-127, `columns_of`: "The columns `request` names, its `y`, `x` and group in that order, each once; for a request drawn from a run table, that table's columns."
   - Expected: given "that table's columns", that a table request returns every column of the table.
   - Confusion: the code returns only the y, x and group names, which happen to be columns of the table.
   - Cost: a reread.

9. The misfit and no-column refusals in a Report with several requests. Rendered: "The histogram graph draws a number column, but minutes is a number column and site a category column. The kinds that fit: box." and "nope isn't among the columns of clean-orders-3, which are: row_id, minutes, distance_km, site, channel, part."
   - Confusion 1: neither names which `graphs` item or which id. With 20 requests I'd have to hunt for it.
   - Confusion 2: the refusal is raised while the Report is written, so after every step has run. I had to guess whether a typo in one request costs me the whole Report. It does, until I fix it and call go() again (which reruns nothing).
   - Cost: a reread, then a guess.

10. copilot/02-writing-a-run-file.md:75: "Leave `quality_rules` and `graphs` `[]`".
    - This ticket makes `graphs` do something ("Graphs you asked for"). But the one piece of user-facing text that mentions `graphs` tells Copilot to leave it empty. The README (docs/main-readme.md) and Copilot don't describe a `graphs` item's keys (kind, y, x, group, parts, table).
    - To find the kinds I had to trigger a refusal ("\"scatter\" isn't a kind of the Graph menu. Give one of: ..."). To find which kinds take a group, I had to trigger two more refusals ("The box graph takes no group...").
    - The ticket's Done-when step "Adding a request to a finished run's Run file" has no instructions a person can follow.
    - Cost: stuck. This is outside the diff's files, but it is what a reader hits first.

11. eda_helper/report.py:26-28, the module docstring: "drawn from the columns it names of the Clean dataset and Derived sets the run read".
    - The code reads only the first Clean dataset (report.py:804 "read from the first Clean dataset the Run file names"). With two Clean datasets, a column from the second is refused naming only the first.
    - Cost: a moment. I noticed only because I read the private docstring.

12. CONTEXT.md lookup, which counts as a stop: I had to check what a Source line promises (CONTEXT.md:316) to judge stop 1.

Read without a stop: report.py:850-851 "The graphs this run's Graph requests ask for, in the order they are written in the Run file. Each says under it what it was drawn from."; the past-50 list; rules.json:430 `graph_twice` ("items 1 and 2 ask for the same graph, and the run draws it once; remove one."); the Confirmation refusal (rules.json:429); run.py:225-226 in `Run.go`'s docstring.

## Sentences that claim more than their numbers show

- Every requested graph's Source line, from records.py:396: "drawn from 200 rows; none left out". This was a Validation-only draw from 800 rows. The 600 Training and Confirmation rows were left out on purpose, and the Source line is the place the glossary says rows left out are named.
- Every requested graph's caption, from charts_distributions.py:1514: "No row was left out." The same draw, the same problem. Here it reads as a certainty about completeness. It holds only for missing values, which the sentence doesn't say.
- report.py:890: "Each is drawn in full in its file in the Data packet folder". This one is accurate (the SVG is complete), so it is not a finding. I list it only because I checked it.

No Statistics guide sentence is changed by this diff. The requested graphs' method spans ("Freedman–Diaconis, 19 bins", "Tukey's whiskers at 1.5 interquartile ranges") existed before this ticket and were not re-read.

## The three costliest stops

1. Stop 1: the Source line and caption say "none left out" / "No row was left out." on a graph drawn from one part, and the part is never named. Stuck; it undermines n.
2. Stop 10: nothing a user reads explains how to write a Graph request. The Copilot rule R14 says leave `graphs` empty, so the feature can be found only through refusals. Stuck.
3. Stop 3: the past-50 warning counts duplicates and says "by name", while the Report counts after duplicates and lists ids. On 51 items with one duplicate, the warning and the Report disagree. Stuck.
